from django.urls import path

from .views import (
    AdminAdvisorConversationMessagesView,
    AdminAdvisorConversationsView,
    AdminAdvisorDetailView,
    AdminAdvisorInquiriesView,
    AdminAdvisorListView,
    AdminAdvisorMeetingsView,
    AdvisorAvailabilityView,
    AdvisorChatView,
    AdvisorInquiryCreateView,
    AdvisorInquiryListView,
    AdvisorInquiryStatusView,
    AdvisorMeetingCancelView,
    AdvisorMeetingListCreateView,
    AdvisorMeetingRespondView,
    AdvisorMeetingRoomView,
    AdvisorRosterView,
    AdvisorSlotsView,
)

urlpatterns = [
    # The AI half — stateless, and the only route here that allows anonymous
    # callers, because the public homepage concierge uses it too.
    path("chat/", AdvisorChatView.as_view(), name="advisor-chat"),
    # Questions sent from the public homepage to a named advisor. The
    # create endpoint is the second route here that allows anonymous callers,
    # and unlike the chat above it answers with nothing: the advisor reads the
    # question in their portal and replies by email.
    path("inquiries/", AdvisorInquiryCreateView.as_view(), name="advisor-inquiry-create"),
    path("inquiries/mine/", AdvisorInquiryListView.as_view(), name="advisor-inquiry-list"),
    path(
        "inquiries/mine/<int:pk>/",
        AdvisorInquiryStatusView.as_view(),
        name="advisor-inquiry-status",
    ),
    # Picking a human advisor.
    path("advisors/", AdvisorRosterView.as_view(), name="advisor-roster"),
    path(
        "advisors/<int:advisor_id>/slots/",
        AdvisorSlotsView.as_view(),
        name="advisor-slots",
    ),
    # Meetings, for both parties.
    path("meetings/", AdvisorMeetingListCreateView.as_view(), name="advisor-meetings"),
    path(
        "meetings/<int:pk>/respond/",
        AdvisorMeetingRespondView.as_view(),
        name="advisor-meeting-respond",
    ),
    path(
        "meetings/<int:pk>/cancel/",
        AdvisorMeetingCancelView.as_view(),
        name="advisor-meeting-cancel",
    ),
    path(
        "meetings/<int:pk>/room/",
        AdvisorMeetingRoomView.as_view(),
        name="advisor-meeting-room",
    ),
    # The advisor's own weekly pattern.
    path("availability/", AdvisorAvailabilityView.as_view(), name="advisor-availability"),
    # Admin → Advisors. Read-only, and the only routes here that name an
    # advisor in the path because the caller is somebody else; everything
    # above either scopes to `request.user` or is a student's own booking.
    path("admin/advisors/", AdminAdvisorListView.as_view(), name="admin-advisor-list"),
    path(
        "admin/advisors/<int:advisor_id>/",
        AdminAdvisorDetailView.as_view(),
        name="admin-advisor-detail",
    ),
    path(
        "admin/advisors/<int:advisor_id>/inquiries/",
        AdminAdvisorInquiriesView.as_view(),
        name="admin-advisor-inquiries",
    ),
    path(
        "admin/advisors/<int:advisor_id>/meetings/",
        AdminAdvisorMeetingsView.as_view(),
        name="admin-advisor-meetings",
    ),
    # The advisor's Q&A threads with signed-in students. Served from here
    # rather than from `messaging`'s own routes because those are scoped to
    # the caller's own conversations — this names somebody else's, which only
    # an admin may ask for.
    path(
        "admin/advisors/<int:advisor_id>/conversations/",
        AdminAdvisorConversationsView.as_view(),
        name="admin-advisor-conversations",
    ),
    path(
        "admin/advisors/<int:advisor_id>/conversations/<int:conversation_id>/messages/",
        AdminAdvisorConversationMessagesView.as_view(),
        name="admin-advisor-conversation-messages",
    ),
]
