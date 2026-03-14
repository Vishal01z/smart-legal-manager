"""
URL patterns for the Documents API.
"""

from django.urls import path
from documents import views

urlpatterns = [
    # Document CRUD
    path('documents/', views.DocumentListCreateView.as_view(), name='document-list-create'),
    path('documents/<int:pk>/', views.DocumentDetailView.as_view(), name='document-detail'),

    # Versions
    path('documents/<int:pk>/versions/', views.DocumentVersionListView.as_view(), name='document-versions'),
    path('documents/<int:pk>/compare/', views.DocumentCompareView.as_view(), name='document-compare'),

    # Update title only
    path('documents/<int:pk>/title/', views.DocumentUpdateTitleView.as_view(), name='document-update-title'),

    # Delete single version
    path('versions/<int:pk>/', views.DocumentVersionDeleteView.as_view(), name='version-delete'),
]