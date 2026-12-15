from urllib.parse import parse_qsl

from django import forms
from django.contrib.auth.models import User
from django.test import TestCase
from django.test.client import RequestFactory
from django.urls import reverse

from jet.templatetags.jet_tags import _keyset_sibling
from jet.templatetags.jet_tags import jet_next_object
from jet.templatetags.jet_tags import jet_previous_object
from jet.templatetags.jet_tags import jet_select2_lookups
from jet.tests.models import SearchableTestModel
from jet.tests.models import TestModel
from jet.utils import get_admin_site
from jet.utils import get_model_queryset


class TagsTestCase(TestCase):
    def setUp(self):
        self.models = []
        self.searchable_models = []
        self.user = User.objects.create_superuser(
            "admin", "admin@example.com", "password"
        )
        self.factory = RequestFactory()

        self.models.append(TestModel.objects.create(field1="first", field2=1))
        self.models.append(TestModel.objects.create(field1="second", field2=2))
        self.searchable_models.append(
            SearchableTestModel.objects.create(field1="first", field2=1)
        )
        self.searchable_models.append(
            SearchableTestModel.objects.create(field1="second", field2=2)
        )

    def _admin_request(self, url):
        request = self.factory.get(url)
        request.user = self.user
        return request

    def test_select2_lookups(self):
        class TestForm(forms.Form):
            form_field = forms.ModelChoiceField(SearchableTestModel.objects)

        value = self.searchable_models[0]

        form = TestForm(initial={"form_field": value.pk})
        field = form["form_field"]
        field = jet_select2_lookups(field)
        choices = [choice for choice in field.field.choices]

        self.assertEqual(len(choices), 1)
        self.assertEqual(choices[0][0], value.pk)

    def test_select2_lookups_posted(self):
        class TestForm(forms.Form):
            form_field = forms.ModelChoiceField(SearchableTestModel.objects)

        value = self.searchable_models[0]

        form = TestForm(data={"form_field": value.pk})
        field = form["form_field"]
        field = jet_select2_lookups(field)
        choices = [choice for choice in field.field.choices]

        self.assertEqual(len(choices), 1)
        self.assertEqual(choices[0][0], value.pk)

    def test_non_select2_lookups(self):
        class TestForm(forms.Form):
            form_field = forms.ModelChoiceField(TestModel.objects)

        value = self.searchable_models[0]

        form = TestForm(initial={"form_field": value.pk})
        field = form["form_field"]
        field = jet_select2_lookups(field)
        choices = [choice for choice in field.field.choices]

        self.assertEqual(len(choices), len(self.models) + 1)

    def test_jet_sibling_object_next_url(self):
        instance = self.models[0]
        ordering_field = 1  # field1 in list_display
        preserved_filters = "_changelist_filters=o%%3D%d" % ordering_field

        expected_url = (
            reverse(
                "admin:%s_%s_change"
                % (TestModel._meta.app_label, TestModel._meta.model_name),
                args=(self.models[1].pk,),
            )
            + "?"
            + preserved_filters
        )

        context = {
            "original": instance,
            "preserved_filters": preserved_filters,
            "request": self._admin_request(expected_url),
        }

        actual_url = jet_next_object(context)["url"]

        self.assertEqual(actual_url, expected_url)

    def test_jet_sibling_object_previous_url(self):
        instance = self.models[0]
        ordering_field = 1  # field1 in list_display
        preserved_filters = "_changelist_filters=o%%3D%d" % ordering_field

        changelist_url = (
            reverse(
                "admin:%s_%s_change"
                % (TestModel._meta.app_label, TestModel._meta.model_name),
                args=(self.models[1].pk,),
            )
            + "?"
            + preserved_filters
        )

        context = {
            "original": instance,
            "preserved_filters": preserved_filters,
            "request": self._admin_request(changelist_url),
        }

        previous_object = jet_previous_object(context)
        expected_object = None

        self.assertEqual(previous_object, expected_object)

    def test_jet_sibling_object_keyset_matches_full_scan(self):
        for i in range(12):
            TestModel.objects.create(field1="x%d" % (i % 3), field2=i % 4)
        for o in ["", "1", "-1", "2", "-2", "2.-1", "-2.1"]:
            pf = "_changelist_filters=o%%3D%s" % o if o else ""
            request = self._admin_request("/")
            qs = get_model_queryset(
                get_admin_site({"request": request}),
                TestModel,
                request,
                dict(parse_qsl(pf)),
            )
            ordered = list(qs.values_list("pk", flat=True))
            for obj in TestModel.objects.filter(pk__in=ordered):
                pos = ordered.index(obj.pk)
                ctx = {"original": obj, "preserved_filters": pf, "request": request}
                prev, nxt = jet_previous_object(ctx), jet_next_object(ctx)
                exp_prev = ordered[pos - 1] if pos > 0 else None
                exp_next = ordered[pos + 1] if pos + 1 < len(ordered) else None
                self.assertEqual(
                    prev and prev["url"].split("/")[-3], exp_prev and str(exp_prev)
                )
                self.assertEqual(
                    nxt and nxt["url"].split("/")[-3], exp_next and str(exp_next)
                )

    def test_keyset_sibling_falls_back_for_nullable_ordering(self):
        # gt/lt never match NULL rows, so a nullable sort column must use the scan
        qs = User.objects.order_by("last_login", "pk")
        self.assertIs(_keyset_sibling(qs, self.user, True), False)

    def test_jet_get_side_menu_compact_reads_runtime_setting(self):
        from django.test import override_settings

        from jet.templatetags.jet_tags import jet_get_side_menu_compact

        with override_settings(JET_SIDE_MENU_COMPACT=True):
            self.assertTrue(
                jet_get_side_menu_compact({"request": self._admin_request("/")})
            )
        with override_settings(JET_SIDE_MENU_COMPACT=False):
            self.assertFalse(
                jet_get_side_menu_compact({"request": self._admin_request("/")})
            )
