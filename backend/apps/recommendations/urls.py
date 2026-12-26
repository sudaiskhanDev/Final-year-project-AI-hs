
from django.urls import path

from apps.recommendations.views import recommendation_test_data


urlpatterns = [
    path(
        "test-data/",
        recommendation_test_data,
        name="recommendation-test-data",
    ),
]
