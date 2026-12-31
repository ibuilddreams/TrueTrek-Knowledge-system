from django.urls import path

from .views import (
    ExamConsentStateView,
    ExamEventReportView,
    ExamGuardianConsentRequestView,
    ExamIntegrityPolicyView,
    ExamRecordingSegmentView,
    ExamRecordingStatusView,
    ExamRecordingUploadView,
    ExamSessionAcknowledgeView,
    ExamSessionDetailView,
    ExamSessionEndView,
    ExamSessionReviewDetailView,
    ExamSessionReviewListView,
    ExamStudentConsentView,
    GuardianConsentView,
)

urlpatterns = [
    # The student, before and during their own sitting.
    path("quizzes/<int:quiz_id>/conditions/", ExamConsentStateView.as_view()),
    path("consent/student/", ExamStudentConsentView.as_view()),
    path("consent/guardian/request/", ExamGuardianConsentRequestView.as_view()),
    path("sessions/<int:session_id>/", ExamSessionDetailView.as_view()),
    path("sessions/<int:session_id>/acknowledge/", ExamSessionAcknowledgeView.as_view()),
    path("sessions/<int:session_id>/events/", ExamEventReportView.as_view()),
    path("sessions/<int:session_id>/recording/", ExamRecordingUploadView.as_view()),
    path("sessions/<int:session_id>/recording/status/", ExamRecordingStatusView.as_view()),
    path("sessions/<int:session_id>/end/", ExamSessionEndView.as_view()),
    # The adult, with no account at all.
    path("consent/guardian/", GuardianConsentView.as_view()),
    # The reviewer.
    path("review/sessions/", ExamSessionReviewListView.as_view()),
    path("review/sessions/<int:session_id>/", ExamSessionReviewDetailView.as_view()),
    path("review/segments/<int:segment_id>/", ExamRecordingSegmentView.as_view()),
    path("policies/<int:quiz_id>/", ExamIntegrityPolicyView.as_view()),
]
