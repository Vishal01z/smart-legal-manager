"""
Test Suite for Smart Legal Document Manager.

Covers:
  - Model behaviour
  - VersionService business logic
  - diff_utils comparison logic
  - All API endpoints (CRUD, versioning, compare, title update, delete)

Run with:
    python manage.py test documents
"""

from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework.test import APITestCase, APIClient
from rest_framework import status

from .models import Document, DocumentVersion
from .services.version_service import VersionService
from .utils.diff_utils import calculate_similarity, compare_versions


# =============================================================================
# Helpers
# =============================================================================

def make_user(username='testuser', password='testpass123'):
    return User.objects.create_user(username=username, password=password)


def make_document(user, title='Test Contract', content='Initial content line 1.\nLine 2.'):
    return VersionService.create_document(title=title, content=content, user=user)


# =============================================================================
# Model Tests
# =============================================================================

class DocumentModelTest(TestCase):

    def setUp(self):
        self.user = make_user()

    def test_document_creation_creates_first_version(self):
        doc = make_document(self.user)
        self.assertEqual(doc.versions.count(), 1)
        self.assertEqual(doc.latest_version.version_number, 1)

    def test_document_str(self):
        doc = make_document(self.user, title='NDA Agreement')
        self.assertIn('NDA Agreement', str(doc))

    def test_document_version_str(self):
        doc = make_document(self.user)
        v = doc.latest_version
        self.assertIn('v1', str(v))

    def test_latest_version_property(self):
        doc = make_document(self.user, content='v1 content')
        VersionService.create_new_version(doc, 'v2 content', self.user)
        self.assertEqual(doc.latest_version.version_number, 2)

    def test_version_count_property(self):
        doc = make_document(self.user)
        self.assertEqual(doc.version_count, 1)
        VersionService.create_new_version(doc, 'new content', self.user)
        # Refresh from DB
        doc.refresh_from_db()
        self.assertEqual(doc.version_count, 2)


# =============================================================================
# VersionService Tests
# =============================================================================

class VersionServiceTest(TestCase):

    def setUp(self):
        self.user = make_user()

    def test_create_document_returns_document_instance(self):
        doc = VersionService.create_document('Title', 'Content', self.user)
        self.assertIsInstance(doc, Document)
        self.assertEqual(doc.title, 'Title')
        self.assertEqual(doc.created_by, self.user)

    def test_first_version_number_is_one(self):
        doc = VersionService.create_document('Title', 'Content', self.user)
        self.assertEqual(doc.versions.first().version_number, 1)

    def test_new_version_increments_version_number(self):
        doc = make_document(self.user)
        v2 = VersionService.create_new_version(doc, 'new content', self.user)
        v3 = VersionService.create_new_version(doc, 'newer content', self.user)
        self.assertEqual(v2.version_number, 2)
        self.assertEqual(v3.version_number, 3)

    def test_old_content_is_never_overwritten(self):
        doc = make_document(self.user, content='original content')
        VersionService.create_new_version(doc, 'completely new content', self.user)
        v1 = doc.versions.get(version_number=1)
        self.assertEqual(v1.content, 'original content')

    def test_update_title_does_not_create_new_version(self):
        doc = make_document(self.user)
        version_count_before = doc.versions.count()
        VersionService.update_title(doc, 'New Title')
        self.assertEqual(doc.versions.count(), version_count_before)
        doc.refresh_from_db()
        self.assertEqual(doc.title, 'New Title')

    def test_delete_version_raises_if_only_one_exists(self):
        doc = make_document(self.user)
        only_version = doc.versions.first()
        with self.assertRaises(ValueError):
            VersionService.delete_version(only_version)

    def test_delete_version_succeeds_when_multiple_exist(self):
        doc = make_document(self.user, content='v1')
        v2 = VersionService.create_new_version(doc, 'v2', self.user)
        VersionService.delete_version(v2)
        self.assertEqual(doc.versions.count(), 1)

    def test_delete_document_removes_all_versions(self):
        doc = make_document(self.user)
        VersionService.create_new_version(doc, 'v2', self.user)
        doc_id = doc.id
        VersionService.delete_document(doc)
        self.assertEqual(Document.objects.filter(pk=doc_id).count(), 0)
        self.assertEqual(DocumentVersion.objects.filter(document_id=doc_id).count(), 0)


# =============================================================================
# Diff Utils Tests
# =============================================================================

class DiffUtilsTest(TestCase):

    def test_identical_texts_have_similarity_one(self):
        self.assertEqual(calculate_similarity('hello', 'hello'), 1.0)

    def test_completely_different_texts_have_low_similarity(self):
        sim = calculate_similarity('aaa bbb ccc', 'xyz xyz xyz')
        self.assertLess(sim, 0.5)

    def test_empty_strings_similarity(self):
        self.assertEqual(calculate_similarity('', ''), 1.0)
        self.assertEqual(calculate_similarity('', 'something'), 0.0)

    def test_compare_versions_detects_added_lines(self):
        v1 = 'Clause 1.\nClause 2.'
        v2 = 'Clause 1.\nClause 2.\nClause 3.'
        result = compare_versions(v1, v2)
        self.assertIn('Clause 3.', result['added'])

    def test_compare_versions_detects_removed_lines(self):
        v1 = 'Clause 1.\nClause 2.\nClause 3.'
        v2 = 'Clause 1.\nClause 2.'
        result = compare_versions(v1, v2)
        self.assertIn('Clause 3.', result['removed'])

    def test_compare_versions_summary_keys_present(self):
        result = compare_versions('line a', 'line b')
        self.assertIn('summary', result)
        self.assertIn('added_count', result['summary'])
        self.assertIn('removed_count', result['summary'])
        self.assertIn('similarity_percent', result['summary'])

    def test_compare_identical_versions_all_unchanged(self):
        content = 'Same content.\nSame line 2.'
        result = compare_versions(content, content)
        self.assertEqual(result['added'], [])
        self.assertEqual(result['removed'], [])
        self.assertEqual(result['summary']['similarity_percent'], 100.0)


# =============================================================================
# API Tests
# =============================================================================

class DocumentAPITest(APITestCase):

    def setUp(self):
        self.client = APIClient()
        self.user = make_user()
        # All test requests pass created_by=user.id in body

    # -------------------------------------------------------------------------
    # POST /api/documents/ — Create
    # -------------------------------------------------------------------------

    def test_create_document_returns_201(self):
        response = self.client.post('/api/documents/', {
            'title': 'New Contract',
            'content': 'Contract content here.',
            'created_by': self.user.id,
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['title'], 'New Contract')

    def test_create_document_without_title_returns_400(self):
        response = self.client.post('/api/documents/', {
            'content': 'Some content',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_document_without_content_returns_400(self):
        response = self.client.post('/api/documents/', {
            'title': 'Contract',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_created_document_has_version_count_one(self):
        response = self.client.post('/api/documents/', {
            'title': 'NDA',
            'content': 'NDA content.',
            'created_by': self.user.id,
        }, format='json')
        self.assertEqual(response.data['version_count'], 1)

    # -------------------------------------------------------------------------
    # GET /api/documents/ — List
    # -------------------------------------------------------------------------

    def test_list_documents_returns_200(self):
        make_document(self.user)
        response = self.client.get('/api/documents/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('documents', response.data)
        self.assertGreaterEqual(response.data['count'], 1)

    # -------------------------------------------------------------------------
    # GET /api/documents/{id}/ — Detail
    # -------------------------------------------------------------------------

    def test_get_document_detail_returns_200(self):
        doc = make_document(self.user)
        response = self.client.get(f'/api/documents/{doc.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['id'], doc.id)

    def test_get_nonexistent_document_returns_404(self):
        response = self.client.get('/api/documents/99999/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    # -------------------------------------------------------------------------
    # PUT /api/documents/{id}/ — New Version
    # -------------------------------------------------------------------------

    def test_put_creates_new_version(self):
        doc = make_document(self.user, content='version 1')
        response = self.client.put(f'/api/documents/{doc.id}/', {
            'content': 'version 2 with new clauses added here',
            'created_by': self.user.id,
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['version_number'], 2)

    def test_put_without_content_returns_400(self):
        doc = make_document(self.user)
        response = self.client.put(f'/api/documents/{doc.id}/', {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_original_version_preserved_after_put(self):
        doc = make_document(self.user, content='original')
        self.client.put(f'/api/documents/{doc.id}/', {
            'content': 'updated content',
            'created_by': self.user.id,
        }, format='json')
        v1 = doc.versions.get(version_number=1)
        self.assertEqual(v1.content, 'original')

    # -------------------------------------------------------------------------
    # GET /api/documents/{id}/versions/ — List Versions
    # -------------------------------------------------------------------------

    def test_list_versions_returns_all_versions(self):
        doc = make_document(self.user)
        VersionService.create_new_version(doc, 'v2', self.user)
        response = self.client.get(f'/api/documents/{doc.id}/versions/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['version_count'], 2)

    # -------------------------------------------------------------------------
    # GET /api/documents/{id}/compare/ — Compare
    # -------------------------------------------------------------------------

    def test_compare_returns_diff(self):
        doc = make_document(self.user, content='Line A.\nLine B.')
        VersionService.create_new_version(doc, 'Line A.\nLine B.\nLine C.', self.user)
        response = self.client.get(
            f'/api/documents/{doc.id}/compare/?v1=1&v2=2'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('diff', response.data)
        self.assertIn('Line C.', response.data['diff']['added'])

    def test_compare_missing_params_returns_400(self):
        doc = make_document(self.user)
        response = self.client.get(f'/api/documents/{doc.id}/compare/')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_compare_invalid_version_returns_404(self):
        doc = make_document(self.user)
        response = self.client.get(f'/api/documents/{doc.id}/compare/?v1=1&v2=99')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    # -------------------------------------------------------------------------
    # PATCH /api/documents/{id}/title/ — Update Title
    # -------------------------------------------------------------------------

    def test_patch_title_updates_title(self):
        doc = make_document(self.user, title='Old Title')
        response = self.client.patch(f'/api/documents/{doc.id}/title/', {
            'title': 'Brand New Title',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['document']['title'], 'Brand New Title')

    def test_patch_title_does_not_add_version(self):
        doc = make_document(self.user)
        self.client.patch(f'/api/documents/{doc.id}/title/', {
            'title': 'Updated Title',
        }, format='json')
        self.assertEqual(doc.versions.count(), 1)

    def test_patch_title_without_title_field_returns_400(self):
        doc = make_document(self.user)
        response = self.client.patch(f'/api/documents/{doc.id}/title/', {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    # -------------------------------------------------------------------------
    # DELETE /api/versions/{id}/ — Delete Single Version
    # -------------------------------------------------------------------------

    def test_delete_version_succeeds(self):
        doc = make_document(self.user, content='v1')
        v2 = VersionService.create_new_version(doc, 'v2', self.user)
        response = self.client.delete(f'/api/versions/{v2.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_delete_only_version_returns_400(self):
        doc = make_document(self.user)
        only_version = doc.versions.first()
        response = self.client.delete(f'/api/versions/{only_version.id}/')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_delete_nonexistent_version_returns_404(self):
        response = self.client.delete('/api/versions/99999/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    # -------------------------------------------------------------------------
    # DELETE /api/documents/{id}/ — Delete Document
    # -------------------------------------------------------------------------

    def test_delete_document_removes_it(self):
        doc = make_document(self.user)
        doc_id = doc.id
        response = self.client.delete(f'/api/documents/{doc_id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(Document.objects.filter(pk=doc_id).exists())

    def test_delete_document_cascades_versions(self):
        doc = make_document(self.user)
        doc_id = doc.id
        VersionService.create_new_version(doc, 'v2', self.user)
        self.client.delete(f'/api/documents/{doc_id}/')
        self.assertEqual(DocumentVersion.objects.filter(document_id=doc_id).count(), 0)