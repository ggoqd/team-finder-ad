from django.urls import path

from . import views

app_name = "projects"

urlpatterns = [
    path("list/", views.ProjectListView.as_view(), name="list"),
    path("favorites/", views.FavoriteProjectListView.as_view(), name="favorites"),
    path("create-project/", views.ProjectCreateView.as_view(), name="create"),
    path("<int:pk>/edit/", views.ProjectUpdateView.as_view(), name="edit"),
    # AJAX-эндпоинты из инструкции к заданию.
    path("<int:pk>/toggle-favorite/", views.toggle_favorite_view, name="toggle-favorite"),
    path("<int:pk>/toggle-participate/", views.toggle_participate_view, name="toggle-participate"),
    path("<int:pk>/complete/", views.complete_project_view, name="complete"),
    path("<int:pk>/", views.ProjectDetailView.as_view(), name="detail"),
]
