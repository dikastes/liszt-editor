from django.urls import path
from .. import views

urlpatterns = [
    path('', views.TagListView.as_view(), name = 'tag_list'),
    path('create', views.TagCreateView.as_view(), name = 'tag_create'),
    path('<int:pk>/delete', views.TagDeleteView.as_view(), name = 'tag_delete'),
    path('<int:pk>/update', views.TagUpdateView.as_view(), name = 'tag_update'),
    path('<int:pk>/works', views.TagWorksListView.as_view(), name = 'tag_works'),
    path('<int:pk>/expressions', views.TagExpressionsListView.as_view(), name = 'tag_expressions'),
    path('<int:pk>/manifestations', views.TagManifestationsListView.as_view(), name = 'tag_manifestations'),
    path('<int:pk>/items', views.TagItemsListView.as_view(), name = 'tag_items'),
]
