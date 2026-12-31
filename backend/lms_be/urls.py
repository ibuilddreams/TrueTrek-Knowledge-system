from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path

from common.media_views import serve_ranged
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView
from rest_framework.permissions import AllowAny
from users.views import (
    CustomTokenObtainPairView,
    CustomTokenRefreshView,
    ForgotPasswordView,
    GoogleAuthView,
    LogoutView,
    PublicResendVerificationEmailView,
    ResendVerificationEmailView,
    ResetPasswordView,
    SignupView,
    VerifyEmailView,
)

from users.invitations import (InvitationsView, InvitationApproveView, InvitationLinkView,
    InvitationAcceptView, FeedbackStatusView, FeedbackView, FeedbackEmailRetryView, InvitationEmailRetryView)

urlpatterns = [
    path("api/invitations/", InvitationsView.as_view()),
    path("api/invitations/<uuid:pk>/email/", InvitationEmailRetryView.as_view()),
    path("api/invitations/<uuid:pk>/feedback-email/", FeedbackEmailRetryView.as_view()),
    path("api/invitations/<uuid:pk>/approve/", InvitationApproveView.as_view()),
    path("api/invitations/<uuid:pk>/link/", InvitationLinkView.as_view()),
    path("api/invitations/accept/", InvitationAcceptView.as_view()),
    path("api/feedback/status/", FeedbackStatusView.as_view()),
    path("api/feedback/", FeedbackView.as_view()),
    path('admin/', admin.site.urls),
    path('api/', include('users.urls')),
    path('api/courses/', include('courses.urls')),
    path('api/modules/', include('modules.urls')),
    path('api/lessons/', include('lessons.urls')),
    path('api/quizzes/', include('quizzes.urls')),
    path('api/assignments/', include('assignments.urls')),
    path('api/enrollments/', include('enrollments.urls')),
    path('api/instructors/', include('instructors.urls')),
    path('api/daily-drill/', include('daily_drill.urls')),
    path('api/progress/', include('progress.urls')),
    path('api/dashboard/', include('dashboard.urls')),
    path('api/pathways/', include('pathways.urls')),
    path('api/memberships/', include('memberships.urls')),
    path('api/marketing/', include('marketing.urls')),
    path('api/tiers/', include('tiers.urls')),
    path('api/onboarding/', include('onboarding.urls')),
    path('api/ai-courses/', include('ai_courses.urls')),
    path('api/messaging/', include('messaging.urls')),
    path('api/advisor/', include('advisor.urls')),
    path('api/rewards/', include('rewards.urls')),
    path('api/teacher-requests/', include('teacher_requests.urls')),
    path('api/teacher-onboarding/', include('teacher_onboarding.urls')),
    path('api/advisor-onboarding/', include('advisor_onboarding.urls')),
    path('api/student-onboarding/', include('student_onboarding.urls')),
    path('api/class-feed/', include('class_feed.urls')),
    path('api/warroom/', include('warroom.urls')),
    path('api/notifications/', include('notifications.urls')),
    path('api/student-concerns/', include('student_concerns.urls')),
    path('api/testimonials/', include('testimonials.urls')),
    path('api/quests/', include('quests.urls')),
    path('api/brand-validator/', include('brand_validator.urls')),
    path('api/live-sessions/', include('live_sessions.urls')),
    path('api/wargamer/', include('wargamer.urls')),
    path('api/class-sessions/', include('class_sessions.urls')),
    path('api/products/', include('products.urls')),
    path('api/partnerships/', include('partnerships.urls')),
    path('api/join-team/', include('join_team.urls')),
    path('api/payments/', include('payments.urls')),
    path('api/exam-integrity/', include('exam_integrity.urls')),
    path('api/auth/login/', CustomTokenObtainPairView.as_view()),
    path('api/auth/signup/', SignupView.as_view()),
    path('api/auth/google/', GoogleAuthView.as_view()),
    path('api/auth/refresh/', CustomTokenRefreshView.as_view()),
    path('api/auth/forgot-password/', ForgotPasswordView.as_view()),
    path('api/auth/reset-password/', ResetPasswordView.as_view()),
    path('api/auth/verify-email/', VerifyEmailView.as_view()),
    path('api/auth/resend-verification/', ResendVerificationEmailView.as_view()),
    # The same link for somebody who cannot sign in to ask for one — answers
    # every address identically, so it says nothing about which exist.
    path(
        'api/auth/resend-verification/public/',
        PublicResendVerificationEmailView.as_view(),
    ),
    path('api/schema/', SpectacularAPIView.as_view(permission_classes=[AllowAny]), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema', permission_classes=[AllowAny]), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema', permission_classes=[AllowAny]), name='redoc'),
]

if settings.DEBUG:
    media_prefix = settings.MEDIA_URL.lstrip('/')
    urlpatterns += [
        re_path(rf'^{media_prefix}(?P<path>.*)$', serve_ranged, {'document_root': settings.MEDIA_ROOT}),
    ]
