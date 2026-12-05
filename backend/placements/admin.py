from django.contrib import admin

from placements.models import (
    Application,
    Company,
    Interview,
    InterviewResult,
    Job,
    JobRequirement,
    Notification,
    PlacementDrive,
    Resume,
)

admin.site.register(Company)
admin.site.register(Resume)
admin.site.register(PlacementDrive)
admin.site.register(Job)
admin.site.register(JobRequirement)
admin.site.register(Application)
admin.site.register(Interview)
admin.site.register(InterviewResult)
admin.site.register(Notification)
