"""Querysets for reverse relations from dmad entities into edwoca.

This module is the single source of truth for both the relation list views and
the counts shown in the dmad detail menu.
"""

from .models import Work, Expression, Manifestation, Item, Letter


# Corporation

def corporation_stitched_manifestations(obj):
    return Manifestation.objects.filter(stitcher=obj)


def corporation_published_manifestations(obj):
    return Manifestation.objects.filter(publications__publisher=obj)


def corporation_library_items(obj):
    return Item.objects.filter(signatures__library__corporation=obj)


def corporation_provenance_items(obj):
    return Item.objects.filter(corporation_provenance_stations__owner=obj)


def corporation_letters_sent(obj):
    return Letter.objects.filter(sendercorporation_relations__corporation=obj)


def corporation_letters_received(obj):
    return Letter.objects.filter(receivercorporation_relations__corporation=obj)


def corporation_referencing_works(obj):
    return Work.objects.filter(reference_corporations=obj)


def corporation_referencing_expressions(obj):
    return Expression.objects.filter(reference_corporations=obj)


# Person

def person_provenance_items(obj):
    return Item.objects.filter(person_provenance_stations__owner=obj)


def person_item_handwritings(obj):
    return Item.objects.filter(handwritings__writer=obj)


def person_annotation_handwritings(obj):
    return Item.objects.filter(annotations__handwritings__writer=obj)


def person_manifestation_title_handwritings(obj):
    return Manifestation.objects.filter(titles__handwritings__writer=obj)


def person_letters_sent(obj):
    return Letter.objects.filter(senderperson_relations__person=obj)


def person_letters_received(obj):
    return Letter.objects.filter(receiverperson_relations__person=obj)


def person_referencing_works(obj):
    return Work.objects.filter(reference_persons=obj)


def person_referencing_expressions(obj):
    return Expression.objects.filter(reference_persons=obj)


# Place

def place_published_manifestations(obj):
    return Manifestation.objects.filter(publications__place_relations__place=obj)


def place_item_person_dedications(obj):
    return Item.objects.filter(itempersondedication__place=obj)


def place_item_corporation_dedications(obj):
    return Item.objects.filter(itemcorporationdedication__place=obj)


def place_manifestation_person_dedications(obj):
    return Manifestation.objects.filter(manifestation_person_dedications__place=obj)


def place_manifestation_corporation_dedications(obj):
    return Manifestation.objects.filter(manifestation_corporation_dedications__place=obj)


def place_item_places(obj):
    return Item.objects.filter(itemplace__place=obj)


def place_manifestation_places(obj):
    return Manifestation.objects.filter(manifestationplace__place=obj)


def place_letters_sent(obj):
    return Letter.objects.filter(senderplace_relations__place=obj)


def place_letters_received(obj):
    return Letter.objects.filter(receiverplace_relations__place=obj)


def place_works(obj):
    return Work.objects.filter(place_of_creation=obj)


def place_referencing_works(obj):
    return Work.objects.filter(reference_places=obj)


def place_referencing_expressions(obj):
    return Expression.objects.filter(reference_places=obj)


# SubjectTerm

def subject_term_referencing_works(obj):
    return Work.objects.filter(reference_subject_terms=obj)


def subject_term_referencing_expressions(obj):
    return Expression.objects.filter(reference_subject_terms=obj)


# Work (dmont)

def work_referencing_works(obj):
    return Work.objects.filter(reference_works=obj)


def work_referencing_expressions(obj):
    return Expression.objects.filter(reference_works=obj)
