"""Baseline: an idiomatic Django REST Framework endpoint, served unchanged."""

from django.urls import path
from rest_framework import generics, serializers

from benchmarks.models import BenchItem


class BenchItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = BenchItem
        fields = [
            "id",
            "sku",
            "name",
            "description",
            "category",
            "price",
            "quantity",
            "rating",
            "is_active",
            "created_at",
            "updated_at",
        ]


class BenchItemList(generics.ListAPIView):
    serializer_class = BenchItemSerializer

    def get_queryset(self):
        limit = max(1, min(int(self.request.query_params.get("limit", 100)), 1000))
        return BenchItem.objects.filter(is_active=True).order_by("id")[:limit]


class BenchItemDetail(generics.RetrieveAPIView):
    serializer_class = BenchItemSerializer
    queryset = BenchItem.objects.all()


urlpatterns = [
    path("bench/drf/items", BenchItemList.as_view()),
    path("bench/drf/items/<int:pk>", BenchItemDetail.as_view()),
]
