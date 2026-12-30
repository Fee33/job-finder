from django.urls import path

from jobs import views

urlpatterns = [
    path("", views.job_list, name="job_list"),
    path("jobs/<int:pk>/mark/", views.mark_job, name="mark_job"),
    path("export.csv", views.export_csv, name="export_csv"),
    path("insights/", views.insights, name="insights"),
]
