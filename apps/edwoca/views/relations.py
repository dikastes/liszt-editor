from django.shortcuts import get_object_or_404
from django.utils.translation import gettext_lazy as _

from liszt_util.tools import camel_to_snake_case

from dmad_on_django.models import Corporation, Person, Place, SubjectTerm
from dmad_on_django.registry import get_links
from dmont.models import Work as DmontWork

from .base import EdwocaListView
from .. import relations
from ..models import Work, Expression, Manifestation, Item, Letter


class DmadReverseRelationView(EdwocaListView):
    """Base view for a single reverse relation of a dmad entity.

    The dmad object is identified by ``pk``. The concrete subclass provides the
    target model, the dmad model and the relation queryset.
    """

    template_name = 'edwoca/dmad_related_list.html'
    dmad_model = None
    page_title = ''

    def get_dmad_object(self):
        return get_object_or_404(self.dmad_model, pk=self.kwargs['pk'])

    def get_relation_queryset(self, obj):
        raise NotImplementedError('Subclasses must implement get_relation_queryset().')

    def get_queryset(self):
        self.dmad_object = self.get_dmad_object()
        return self.get_relation_queryset(self.dmad_object).distinct()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['object'] = self.dmad_object
        context['entity_type'] = camel_to_snake_case(self.dmad_model.__name__)
        context['page_title'] = self.page_title
        context['reverse_links'] = get_links(self.dmad_object)
        return context


# Corporation

class CorporationStitchedManifestationsView(DmadReverseRelationView):
    model = Manifestation
    dmad_model = Corporation
    page_title = _('stitched manifestations')

    def get_relation_queryset(self, obj):
        return relations.corporation_stitched_manifestations(obj)


class CorporationPublishedManifestationsView(DmadReverseRelationView):
    model = Manifestation
    dmad_model = Corporation
    page_title = _('published manifestations')

    def get_relation_queryset(self, obj):
        return relations.corporation_published_manifestations(obj)


class CorporationLibraryItemsView(DmadReverseRelationView):
    model = Item
    dmad_model = Corporation
    page_title = _('library items')

    def get_relation_queryset(self, obj):
        return relations.corporation_library_items(obj)


class CorporationProvenanceItemsView(DmadReverseRelationView):
    model = Item
    dmad_model = Corporation
    page_title = _('provenance')

    def get_relation_queryset(self, obj):
        return relations.corporation_provenance_items(obj)


class CorporationLettersSentView(DmadReverseRelationView):
    model = Letter
    dmad_model = Corporation
    page_title = _('letters sent')

    def get_relation_queryset(self, obj):
        return relations.corporation_letters_sent(obj)


class CorporationLettersReceivedView(DmadReverseRelationView):
    model = Letter
    dmad_model = Corporation
    page_title = _('letters received')

    def get_relation_queryset(self, obj):
        return relations.corporation_letters_received(obj)


class CorporationReferencingWorksView(DmadReverseRelationView):
    model = Work
    dmad_model = Corporation
    page_title = _('referencing works')

    def get_relation_queryset(self, obj):
        return relations.corporation_referencing_works(obj)


class CorporationReferencingExpressionsView(DmadReverseRelationView):
    model = Expression
    dmad_model = Corporation
    page_title = _('referencing expressions')

    def get_relation_queryset(self, obj):
        return relations.corporation_referencing_expressions(obj)


# Person

class PersonProvenanceItemsView(DmadReverseRelationView):
    model = Item
    dmad_model = Person
    page_title = _('provenance')

    def get_relation_queryset(self, obj):
        return relations.person_provenance_items(obj)


class PersonItemHandwritingsView(DmadReverseRelationView):
    model = Item
    dmad_model = Person
    page_title = _('handwritings (items)')

    def get_relation_queryset(self, obj):
        return relations.person_item_handwritings(obj)


class PersonAnnotationHandwritingsView(DmadReverseRelationView):
    model = Item
    dmad_model = Person
    page_title = _('handwritings (annotations)')

    def get_relation_queryset(self, obj):
        return relations.person_annotation_handwritings(obj)


class PersonManifestationTitleHandwritingsView(DmadReverseRelationView):
    model = Manifestation
    dmad_model = Person
    page_title = _('handwritings (manifestation titles)')

    def get_relation_queryset(self, obj):
        return relations.person_manifestation_title_handwritings(obj)


class PersonLettersSentView(DmadReverseRelationView):
    model = Letter
    dmad_model = Person
    page_title = _('letters sent')

    def get_relation_queryset(self, obj):
        return relations.person_letters_sent(obj)


class PersonLettersReceivedView(DmadReverseRelationView):
    model = Letter
    dmad_model = Person
    page_title = _('letters received')

    def get_relation_queryset(self, obj):
        return relations.person_letters_received(obj)


class PersonReferencingWorksView(DmadReverseRelationView):
    model = Work
    dmad_model = Person
    page_title = _('referencing works')

    def get_relation_queryset(self, obj):
        return relations.person_referencing_works(obj)


class PersonReferencingExpressionsView(DmadReverseRelationView):
    model = Expression
    dmad_model = Person
    page_title = _('referencing expressions')

    def get_relation_queryset(self, obj):
        return relations.person_referencing_expressions(obj)


# Place

class PlacePublishedManifestationsView(DmadReverseRelationView):
    model = Manifestation
    dmad_model = Place
    page_title = _('published manifestations')

    def get_relation_queryset(self, obj):
        return relations.place_published_manifestations(obj)


class PlaceItemPersonDedicationsView(DmadReverseRelationView):
    model = Item
    dmad_model = Place
    page_title = _('item dedications (persons)')

    def get_relation_queryset(self, obj):
        return relations.place_item_person_dedications(obj)


class PlaceItemCorporationDedicationsView(DmadReverseRelationView):
    model = Item
    dmad_model = Place
    page_title = _('item dedications (corporations)')

    def get_relation_queryset(self, obj):
        return relations.place_item_corporation_dedications(obj)


class PlaceManifestationPersonDedicationsView(DmadReverseRelationView):
    model = Manifestation
    dmad_model = Place
    page_title = _('manifestation dedications (persons)')

    def get_relation_queryset(self, obj):
        return relations.place_manifestation_person_dedications(obj)


class PlaceManifestationCorporationDedicationsView(DmadReverseRelationView):
    model = Manifestation
    dmad_model = Place
    page_title = _('manifestation dedications (corporations)')

    def get_relation_queryset(self, obj):
        return relations.place_manifestation_corporation_dedications(obj)


class PlaceItemPlacesView(DmadReverseRelationView):
    model = Item
    dmad_model = Place
    page_title = _('items')

    def get_relation_queryset(self, obj):
        return relations.place_item_places(obj)


class PlaceManifestationPlacesView(DmadReverseRelationView):
    model = Manifestation
    dmad_model = Place
    page_title = _('manifestations')

    def get_relation_queryset(self, obj):
        return relations.place_manifestation_places(obj)


class PlaceLettersSentView(DmadReverseRelationView):
    model = Letter
    dmad_model = Place
    page_title = _('letters sent')

    def get_relation_queryset(self, obj):
        return relations.place_letters_sent(obj)


class PlaceLettersReceivedView(DmadReverseRelationView):
    model = Letter
    dmad_model = Place
    page_title = _('letters received')

    def get_relation_queryset(self, obj):
        return relations.place_letters_received(obj)


class PlaceWorksView(DmadReverseRelationView):
    model = Work
    dmad_model = Place
    page_title = _('works')

    def get_relation_queryset(self, obj):
        return relations.place_works(obj)


class PlaceReferencingWorksView(DmadReverseRelationView):
    model = Work
    dmad_model = Place
    page_title = _('referencing works')

    def get_relation_queryset(self, obj):
        return relations.place_referencing_works(obj)


class PlaceReferencingExpressionsView(DmadReverseRelationView):
    model = Expression
    dmad_model = Place
    page_title = _('referencing expressions')

    def get_relation_queryset(self, obj):
        return relations.place_referencing_expressions(obj)


# SubjectTerm

class SubjectTermReferencingWorksView(DmadReverseRelationView):
    model = Work
    dmad_model = SubjectTerm
    page_title = _('referencing works')

    def get_relation_queryset(self, obj):
        return relations.subject_term_referencing_works(obj)


class SubjectTermReferencingExpressionsView(DmadReverseRelationView):
    model = Expression
    dmad_model = SubjectTerm
    page_title = _('referencing expressions')

    def get_relation_queryset(self, obj):
        return relations.subject_term_referencing_expressions(obj)


# Work (dmont)

class DmontWorkReferencingWorksView(DmadReverseRelationView):
    model = Work
    dmad_model = DmontWork
    page_title = _('referencing works')

    def get_relation_queryset(self, obj):
        return relations.work_referencing_works(obj)


class DmontWorkReferencingExpressionsView(DmadReverseRelationView):
    model = Expression
    dmad_model = DmontWork
    page_title = _('referencing expressions')

    def get_relation_queryset(self, obj):
        return relations.work_referencing_expressions(obj)


DmadWorkReferencingWorksView = DmontWorkReferencingWorksView
DmadWorkReferencingExpressionsView = DmontWorkReferencingExpressionsView
