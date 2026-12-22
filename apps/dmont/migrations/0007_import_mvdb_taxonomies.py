# Generated manually for the MVDB genre/instrument taxonomy import.

import csv
import logging
from collections import Counter, defaultdict
from pathlib import Path

from django.conf import settings
from django.db import migrations

logger = logging.getLogger(__name__)


def _collect_entries(csv_path, *, include_abbreviation=False):
    """Collect taxonomy entries keyed by GND id from an MVDB CSV file.

    The ``sub``/``super`` columns contain GND ids. An entry's name is
    taken from its ``sub_name`` when it appears as a subordinate entry;
    for top-level entries that only occur as ``super``, the most common
    ``super_name`` is used. The first ``super`` occurrence wins when a
    subordinate entry lists more than one parent.
    """
    entries = {}
    sub_names = {}
    super_name_counts = defaultdict(Counter)
    abbreviations = {}
    parents = {}

    def ensure(gnd_id):
        entries.setdefault(gnd_id, gnd_id)

    with open(csv_path, encoding='utf-8-sig', newline='') as file:
        for row in csv.DictReader(file):
            sub_gnd_id = (row.get('sub') or '').strip()
            super_gnd_id = (row.get('super') or '').strip()
            if not sub_gnd_id or not super_gnd_id:
                raise ValueError(f'Missing sub/super GND id in {csv_path}: {row!r}')

            ensure(sub_gnd_id)
            ensure(super_gnd_id)

            sub_name = (row.get('sub_name') or '').strip()
            if sub_name:
                sub_names.setdefault(sub_gnd_id, sub_name)

            super_name = (row.get('super_name') or '').strip()
            if super_name:
                super_name_counts[super_gnd_id][super_name] += 1

            parents.setdefault(sub_gnd_id, super_gnd_id)

            if include_abbreviation:
                abbreviation = (row.get('shorthand') or '').strip()
                if abbreviation:
                    abbreviations.setdefault(sub_gnd_id, abbreviation)

    collected = []
    for gnd_id in entries:
        if sub_name := sub_names.get(gnd_id):
            name = sub_name
        elif super_name_counts[gnd_id]:
            name = super_name_counts[gnd_id].most_common(1)[0][0]
        else:
            name = ''

        collected.append(
            {
                'gnd_id': gnd_id,
                'name': name,
                'abbreviation': abbreviations.get(gnd_id),
                'parent_gnd_id': parents.get(gnd_id),
            }
        )
    return collected


def _is_ephemeral_database(schema_editor):
    """Whether this looks like a throwaway (test) database.

    Fetching hundreds of GND records over the network must not happen
    while building a test database; the DMont rows are still created,
    just without DMAD links.
    """
    name = str(schema_editor.connection.settings_dict.get('NAME') or '')
    return name == ':memory:' or 'mode=memory' in name or name.startswith('test')


def _fetch_subject_term(gnd_id, *, schema_editor, cache):
    """Trigger the DMAD GND import for ``gnd_id`` and return the term.

    Uses DMAD's ``SubjectTerm.fetch_or_get``, which downloads the GND
    record (names, broader terms, category) on first use. Failures are
    logged and treated as "no term" so a single bad GND id or a network
    hiccup does not abort the whole migration. Results (including
    failures) are cached per migration run.
    """
    if gnd_id in cache:
        return cache[gnd_id]
    if _is_ephemeral_database(schema_editor):
        cache[gnd_id] = None
        return None

    from dmad_on_django.models import SubjectTerm

    try:
        subject_term = SubjectTerm.fetch_or_get(gnd_id)
    except Exception as exc:  # network errors, GND API errors, partial data
        logger.warning('Could not fetch GND data for %s: %s', gnd_id, exc)
        cache[gnd_id] = None
        return None

    # fetch_or_get may leave a stub without names after a partial
    # failure; only link terms that carry a primary name.
    try:
        if not subject_term.names.filter(status='P').exists():
            subject_term = None
    except Exception as exc:
        logger.warning('Could not check fetched GND term for %s: %s', gnd_id, exc)
        subject_term = None

    cache[gnd_id] = subject_term
    return subject_term


def _import_taxonomy(
    apps,
    schema_editor,
    *,
    filename,
    model_name,
    name_field,
    include_abbreviation=False,
    dmad_field=None,
    subject_term_cache=None,
):
    model = apps.get_model('dmont', model_name)
    db_alias = schema_editor.connection.alias
    csv_path = Path(settings.BASE_DIR) / 'liszt_csv' / filename
    if not csv_path.is_file():
        return

    entries = _collect_entries(csv_path, include_abbreviation=include_abbreviation)

    # Instrument.abbreviation is unique, but the source table reuses
    # shorthands (e.g. "hrn" for Horn and Bügelhorn). The first entry in
    # file order keeps its abbreviation; later duplicates are left blank.
    existing_abbreviations = (
        set(
            model.objects.using(db_alias)
            .exclude(abbreviation__isnull=True)
            .values_list('abbreviation', flat=True)
        )
        if include_abbreviation
        else set()
    )
    claimed_abbreviations = set()

    objects_by_gnd_id = {}
    for entry in entries:
        kwargs = {name_field: entry['name']}
        if include_abbreviation:
            abbreviation = entry['abbreviation']
            if (
                abbreviation
                and abbreviation not in existing_abbreviations
                and abbreviation not in claimed_abbreviations
            ):
                kwargs['abbreviation'] = abbreviation
                claimed_abbreviations.add(abbreviation)
            else:
                kwargs['abbreviation'] = None

        objects_by_gnd_id[entry['gnd_id']] = model.objects.using(db_alias).create(**kwargs)

    if subject_term_cache is None:
        subject_term_cache = {}

    for entry in entries:
        obj = objects_by_gnd_id[entry['gnd_id']]
        update_fields = []

        parent_gnd_id = entry['parent_gnd_id']
        if parent_gnd_id:
            obj.parent = objects_by_gnd_id[parent_gnd_id]
            update_fields.append('parent')

        if dmad_field:
            subject_term = _fetch_subject_term(
                entry['gnd_id'],
                schema_editor=schema_editor,
                cache=subject_term_cache,
            )
            if subject_term is not None:
                # Assign by id: the historical DMont model would reject
                # the real (non-historical) SubjectTerm instance.
                setattr(obj, f'{dmad_field}_id', subject_term.pk)
                update_fields.append(dmad_field)

        if update_fields:
            obj.save(using=db_alias, update_fields=update_fields)


def import_mvdb_taxonomies(apps, schema_editor):
    # Shared across both taxonomies so a GND id occurring in both files
    # is fetched from the GND only once.
    subject_term_cache = {}
    _import_taxonomy(
        apps,
        schema_editor,
        filename='mvdb_instruments.csv',
        model_name='Instrument',
        name_field='name',
        include_abbreviation=True,
        dmad_field='dmad_instrument',
        subject_term_cache=subject_term_cache,
    )
    _import_taxonomy(
        apps,
        schema_editor,
        filename='mvdb_genres.csv',
        model_name='Genre',
        name_field='genre_name',
        dmad_field='dmad_genre',
        subject_term_cache=subject_term_cache,
    )


class Migration(migrations.Migration):
    dependencies = [
        ('dmont', '0006_genre_parent_instrument_parent_and_more'),
    ]

    operations = [
        migrations.RunPython(
            import_mvdb_taxonomies,
            migrations.RunPython.noop,
        ),
    ]
