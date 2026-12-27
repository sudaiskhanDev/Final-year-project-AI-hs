
from django.urls import path

from apps.recommendations.views import get_recommended_jobs, recommendation_test_data


urlpatterns = [
    path(
        "test-data/",
        recommendation_test_data,
        name="recommendation-test-data",
    ),

    path(
    "suggested-jobs/",
    get_recommended_jobs,
    name="suggested-jobs"
),
]
