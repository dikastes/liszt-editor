"""Registration of reverse links from dmad entities into edwoca.

The providers are evaluated lazily when a dmad detail page is rendered, so no
database queries happen while the app is starting.
"""

from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from dmad_on_django.models import Corporation, Person, Place, SubjectTerm
from dmad_on_django.registry import ReverseLink, register
from dmont.models import Work as DmontWork

from . import relations


def _make_provider(url_name, label, queryset_func, order):
    def provider(obj):
        return ReverseLink(
            label=label,
            url=reverse(f'edwoca:{url_name}', kwargs={'pk': obj.pk}),
            count=queryset_func(obj).distinct().count(),
            order=order,
        )

    return provider


# (model, key, url name, label, queryset function, order)
RELATIONS = [
    # Corporation
    (Corporation, 'stitched_manifestations', 'corporation_stitched_manifestations',
     _('stitched manifestations'), relations.corporation_stitched_manifestations, 10),
    (Corporation, 'published_manifestations', 'corporation_published_manifestations',
     _('published manifestations'), relations.corporation_published_manifestations, 20),
    (Corporation, 'library_items', 'corporation_library_items',
     _('library items'), relations.corporation_library_items, 30),
    (Corporation, 'provenance_items', 'corporation_provenance_items',
     _('provenance'), relations.corporation_provenance_items, 40),
    (Corporation, 'letters_sent', 'corporation_letters_sent',
     _('letters sent'), relations.corporation_letters_sent, 50),
    (Corporation, 'letters_received', 'corporation_letters_received',
     _('letters received'), relations.corporation_letters_received, 60),
    (Corporation, 'referencing_works', 'corporation_referencing_works',
     _('referencing works'), relations.corporation_referencing_works, 70),
    (Corporation, 'referencing_expressions', 'corporation_referencing_expressions',
     _('referencing expressions'), relations.corporation_referencing_expressions, 80),

    # Person
    (Person, 'provenance_items', 'person_provenance_items',
     _('provenance'), relations.person_provenance_items, 10),
    (Person, 'item_handwritings', 'person_item_handwritings',
     _('handwritings (items)'), relations.person_item_handwritings, 20),
    (Person, 'annotation_handwritings', 'person_annotation_handwritings',
     _('handwritings (annotations)'), relations.person_annotation_handwritings, 30),
    (Person, 'manifestation_title_handwritings', 'person_manifestation_title_handwritings',
     _('handwritings (manifestation titles)'), relations.person_manifestation_title_handwritings, 40),
    (Person, 'letters_sent', 'person_letters_sent',
     _('letters sent'), relations.person_letters_sent, 50),
    (Person, 'letters_received', 'person_letters_received',
     _('letters received'), relations.person_letters_received, 60),
    (Person, 'referencing_works', 'person_referencing_works',
     _('referencing works'), relations.person_referencing_works, 70),
    (Person, 'referencing_expressions', 'person_referencing_expressions',
     _('referencing expressions'), relations.person_referencing_expressions, 80),

    # Place
    (Place, 'published_manifestations', 'place_published_manifestations',
     _('published manifestations'), relations.place_published_manifestations, 10),
    (Place, 'item_person_dedications', 'place_item_person_dedications',
     _('item dedications (persons)'), relations.place_item_person_dedications, 20),
    (Place, 'item_corporation_dedications', 'place_item_corporation_dedications',
     _('item dedications (corporations)'), relations.place_item_corporation_dedications, 30),
    (Place, 'manifestation_person_dedications', 'place_manifestation_person_dedications',
     _('manifestation dedications (persons)'), relations.place_manifestation_person_dedications, 40),
    (Place, 'manifestation_corporation_dedications', 'place_manifestation_corporation_dedications',
     _('manifestation dedications (corporations)'), relations.place_manifestation_corporation_dedications, 50),
    (Place, 'item_places', 'place_item_places',
     _('items'), relations.place_item_places, 60),
    (Place, 'manifestation_places', 'place_manifestation_places',
     _('manifestations'), relations.place_manifestation_places, 70),
    (Place, 'letters_sent', 'place_letters_sent',
     _('letters sent'), relations.place_letters_sent, 80),
    (Place, 'letters_received', 'place_letters_received',
     _('letters received'), relations.place_letters_received, 90),
    (Place, 'works', 'place_works',
     _('works'), relations.place_works, 100),
    (Place, 'referencing_works', 'place_referencing_works',
     _('referencing works'), relations.place_referencing_works, 110),
    (Place, 'referencing_expressions', 'place_referencing_expressions',
     _('referencing expressions'), relations.place_referencing_expressions, 120),

    # SubjectTerm
    (SubjectTerm, 'referencing_works', 'subject_term_referencing_works',
     _('referencing works'), relations.subject_term_referencing_works, 10),
    (SubjectTerm, 'referencing_expressions', 'subject_term_referencing_expressions',
     _('referencing expressions'), relations.subject_term_referencing_expressions, 20),

    # Work (dmont)
    (DmontWork, 'referencing_works', 'work_referencing_works',
     _('referencing works'), relations.work_referencing_works, 10),
    (DmontWork, 'referencing_expressions', 'work_referencing_expressions',
     _('referencing expressions'), relations.work_referencing_expressions, 20),
]


def register_all():
    for model, key, url_name, label, queryset_func, order in RELATIONS:
        register(
            model,
            key,
            _make_provider(url_name, label, queryset_func, order),
            order=order,
        )
