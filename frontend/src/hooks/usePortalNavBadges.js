"use client";

import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { useAuth } from "@/hooks/useAuth";
import { useUnreadMessagesCount } from "@/hooks/useUnreadMessagesCount";
import { getNotifications } from "@/services/notificationsService";
import { notificationDestinationSlug } from "@/components/features/portal/shell/notificationRoutes";
import { portalBadgeKeyForSlug } from "@/components/features/portal/shell/portalNav";

/**
 * Sidebar alert counts for the signed-in portal rail.
 *
 * Built from what the app already polls elsewhere:
 * - unread conversations (`useUnreadMessagesCount` / Account menu)
 * - unread in-app notifications, routed to the matching nav `badge` via
 *   `notificationRoutes` + `portalBadgeKeyForSlug`
 *
 * Nothing new is invented: a class_session notification lights Live classes
 * because that is already where tapping the notification goes.
 */
export function usePortalNavBadges(role) {
  const { isAuthenticated } = useAuth();
  const unreadConversations = useUnreadMessagesCount();

  const notificationsQuery = useQuery({
    queryKey: ["notifications", "nav-badges", role],
    queryFn: async () => {
      const response = await getNotifications({ page: 1, pageSize: 50 });
      return response?.data?.results || [];
    },
    enabled: Boolean(isAuthenticated && role),
    refetchInterval: isAuthenticated ? 20000 : false,
  });

  return useMemo(() => {
    const badges = {};

    if (unreadConversations > 0) {
      badges.messages = unreadConversations;
    }

    for (const notification of notificationsQuery.data || []) {
      if (notification?.is_read) continue;
      const slug = notificationDestinationSlug(role, notification.related_object_type);
      // Dashboard onboarding notices stay on the bell — a rail badge on the
      // home item would pulse permanently after every decision email.
      if (!slug || slug === "dashboard") continue;
      const key = portalBadgeKeyForSlug(role, slug);
      if (!key) continue;
      badges[key] = (badges[key] || 0) + 1;
    }

    return badges;
  }, [role, unreadConversations, notificationsQuery.data]);
}
