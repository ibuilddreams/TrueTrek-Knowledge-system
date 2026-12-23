"use client";

import { useEffect, useRef } from "react";
import { useDispatch, useSelector } from "react-redux";
import { usePathname, useRouter } from "next/navigation";
import {
  authCleared,
  authFailed,
  authLoading,
  authSucceeded,
} from "@/store/slices/auth/authSlice";
import {
  clearBackendSession,
  fetchCurrentUser,
  getStoredBackendUser,
} from "@/services/authService";
import { addErrorInterceptor } from "@/services/apiClient";
import { ROUTES, isPortalPathname } from "@/constants/routes";
import { toastError } from "@/lib/toast";
import { selectLogoutStage } from "@/store/slices/ui/uiSlice";

export default function AuthProvider({ children }) {
  const dispatch = useDispatch();
  const router = useRouter();
  const pathname = usePathname();
  const pathnameRef = useRef(pathname);
  pathnameRef.current = pathname;
  const hadSessionRef = useRef(false);
  const logoutStage = useSelector(selectLogoutStage);
  const logoutStageRef = useRef(logoutStage);
  logoutStageRef.current = logoutStage;

  useEffect(() => {
    let cancelled = false;

    async function hydrate() {
      const backendUser = getStoredBackendUser();
      if (backendUser) {
        hadSessionRef.current = true;
        if (!cancelled) dispatch(authSucceeded(backendUser));
        return;
      }

      dispatch(authLoading());

      try {
        const data = await fetchCurrentUser();
        if (cancelled) return;
        if (data?.authenticated && data.user) {
          hadSessionRef.current = true;
          dispatch(authSucceeded(data.user));
        } else {
          dispatch(authCleared());
        }
      } catch (error) {
        if (!cancelled) {
          dispatch(authFailed(error?.message || "Session check failed"));
        }
      }
    }

    hydrate();

    const leaveForClearedCookies = () => {
      if (logoutStageRef.current !== "idle") return;
      if (!hadSessionRef.current || getStoredBackendUser()) return;
      hadSessionRef.current = false;
      clearBackendSession();
      dispatch(authCleared());
      const path = pathnameRef.current || "";
      const signedInPage =
        isPortalPathname(path) ||
        path === ROUTES.DASHBOARD ||
        path.startsWith(`${ROUTES.DASHBOARD}/`) ||
        path === ROUTES.MESSAGES ||
        path === ROUTES.PROFILE;
      if (signedInPage) router.replace(ROUTES.HOME);
    };

    const remove = addErrorInterceptor(async (error) => {
      if (error?.code === "SESSION_EXPIRED") {
        clearBackendSession();
        dispatch(authCleared());
        hadSessionRef.current = false;
        if (pathnameRef.current !== ROUTES.LOGIN) {
          toastError("Session expired. Please log in again.");
          router.replace(ROUTES.LOGIN);
        }
      } else if (error?.status === 401 || error?.code === "UNAUTHORIZED") {
        dispatch(authCleared());
        leaveForClearedCookies();
      }
      throw error;
    });

    const onVisible = () => {
      if (document.visibilityState === "visible") leaveForClearedCookies();
    };
    window.addEventListener("focus", leaveForClearedCookies);
    document.addEventListener("visibilitychange", onVisible);
    const timer = window.setInterval(leaveForClearedCookies, 1500);

    return () => {
      cancelled = true;
      remove();
      window.removeEventListener("focus", leaveForClearedCookies);
      document.removeEventListener("visibilitychange", onVisible);
      window.clearInterval(timer);
    };
  }, [dispatch, router]);

  return children;
}
