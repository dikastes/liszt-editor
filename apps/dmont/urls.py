from django.urls import path
from liszt_util.tools import snake_to_camel_case

from . import views

app_name = 'dmont'

entities = [
    'genre',
    'instrument',
    'work',
    'medium_of_performance',
    'medium_of_performance_instrument',
]

id_bearing_actions = [
    'update',
    'delete',
]

urlpatterns = [
    path('', views.index, name='index'),
]

for entity in entities:
    camel = snake_to_camel_case(entity)
    urlpatterns.extend([
        path(
            f'{entity}s/search/<str:type>',
            getattr(views, f'{camel}SearchView').as_view(),
            name=f'{entity}_search'
        ),
        path(
            f'{entity}s/search',
            getattr(views, f'{camel}SearchView').as_view(),
            name=f'{entity}_search'
        ),
        path(
            f'{entity}s/create',
            getattr(views, f'{camel}CreateView').as_view(),
            name=f'{entity}_create'
        ),
        path(
            f'{entity}s/<str:type>',
            getattr(views, f'{camel}ListView').as_view(),
            name=f'{entity}_list'
        ),
        path(
            f'{entity}s',
            getattr(views, f'{camel}ListView').as_view(),
            name=f'{entity}_list'
        ),
    ])
    for action in id_bearing_actions:
        urlpatterns.append(
            path(
                f'{entity}s/{action}/<int:pk>',
                getattr(views, f'{camel}{snake_to_camel_case(action)}View').as_view(),
                name=f'{entity}_{action}'
            )
        )

urlpatterns.extend([
    path(
        'subject_terms/search',
        views.subject_term_search,
        name='subject_term_search'
    ),
    path(
        'dmad_works/search',
        views.dmad_work_search,
        name='dmad_work_search'
    ),
    path(
        'subject_terms/<int:pk>/genres',
        views.SubjectTermGenresView.as_view(),
        name='subject_term_genres'
    ),
    path(
        'subject_terms/<int:pk>/instruments',
        views.SubjectTermInstrumentsView.as_view(),
        name='subject_term_instruments'
    ),
    path(
        'instruments/<int:pk>/medium-of-performances',
        views.InstrumentMediumOfPerformancesView.as_view(),
        name='instrument_medium_of_performances'
    ),
    path(
        'dmad_works/<int:pk>/works',
        views.DmadWorkWorksView.as_view(),
        name='dmad_work_works'
    ),
])
