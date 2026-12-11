"use client";

import { useCallback } from "react";
import { useDispatch, useSelector } from "react-redux";
import {
  authCleared,
  authFailed,
  authLoading,
  authSucceeded,
  selectAuth,
  selectAuthRole,
  selectAuthUser,
  selectIsAuthenticated,
  selectIsFaculty,
  selectIsStudent,
  setAuthUser,
} from "@/store/slices/auth/authSlice";
import {
  clearBackendSession,
  fetchCurrentUser,
  loginAsFaculty,
  loginAsStudent,
  loginWithCredentials,
  loginWithGoogle,
  logout as logoutRequest,
  markSessionAsAdvisor,
  signup as signupRequest,
} from "@/services/authService";
import { AUTH_ROLES } from "@/constants/auth";
import { getQueryClient } from "@/lib/queryClient";

/**
 * Cookie-backed authentication hook.
 * Tokens never touch Redux or localStorage — only public user fields are mirrored.
 */
export function useAuth() {
  const dispatch = useDispatch();
  const auth = useSelector(selectAuth);
  const user = useSelector(selectAuthUser);
  const isAuthenticated = useSelector(selectIsAuthenticated);
  const role = useSelector(selectAuthRole);
  const isStudent = useSelector(selectIsStudent);
  const isFaculty = useSelector(selectIsFaculty);

  const refreshSession = useCallback(async () => {
    dispatch(authLoading());
    try {
      const data = await fetchCurrentUser();
      if (data?.authenticated && data.user) {
        dispatch(authSucceeded(data.user));
        return data.user;
      }
      dispatch(authCleared());
      return null;
    } catch (error) {
      dispatch(authFailed(error?.message));
      return null;
    }
  }, [dispatch]);

  const loginStudent = useCallback(
    async ({ email, password, name }) => {
      dispatch(authLoading());
      try {
        const data = await loginAsStudent({ email, password, name });
        if (data?.user) {
          getQueryClient().clear();
          dispatch(authSucceeded(data.user));
        }
        return data;
      } catch (error) {
        dispatch(authFailed(error?.message));
        throw error;
      }
    },
    [dispatch]
  );

  const loginFaculty = useCallback(
    async ({ email, password, name }) => {
      dispatch(authLoading());
      try {
        const data = await loginAsFaculty({ email, password, name });
        if (data?.user) {
          getQueryClient().clear();
          dispatch(authSucceeded(data.user));
        }
        return data;
      } catch (error) {
        dispatch(authFailed(error?.message));
        throw error;
      }
    },
    [dispatch]
  );

  // Shared by every backend-session-issuing auth request (password login,
  // signup, Google sign-in) — each just differs in which service call it makes.
  const runAuthRequest = useCallback(
    async (requestFn) => {
      dispatch(authLoading());
      try {
        const data = await requestFn();
        getQueryClient().clear();
        dispatch(authSucceeded(data.user));
        return data;
      } catch (error) {
        dispatch(authFailed(error?.message));
        throw error;
      }
    },
    [dispatch]
  );

  const login = useCallback(
    ({ email, password, remember }) =>
      runAuthRequest(() => loginWithCredentials({ email, password, remember })),
    [runAuthRequest]
  );

  /**
   * Create an account — which signs the new account in, exactly as logging
   * in does, so it goes through the same shared path.
   *
   * `signupRequest` returns the session alongside news of the confirmation
   * link (`emailVerificationSent`, `emailVerificationRequired`), and
   * `runAuthRequest` passes its whole answer back, so the screen can both be
   * routed onward by `useGuestOnlyRoute` and say what is in the applicant's
   * inbox.
   */
  const signup = useCallback(
    (payload) => runAuthRequest(() => signupRequest(payload)),
    [runAuthRequest]
  );

  const loginGoogle = useCallback(
    (credential) => runAuthRequest(() => loginWithGoogle(credential)),
    [runAuthRequest]
  );

  /**
   * Adopt a session that was issued somewhere other than a sign-in form.
   *
   * There is exactly one caller: the confirmation link, which signs the
   * person in as it confirms their address (`verifyEmail` has already
   * written the cookies). The Redux side still has to be told, or every
   * guard on the way to their application would read them as signed out and
   * bounce them back to the login page they were just spared.
   *
   * It clears the query cache for the same reason `runAuthRequest` does: a
   * new identity must not read the previous one's cached answers.
   */
  const adoptSession = useCallback(
    (user) => {
      if (!user) return;
      getQueryClient().clear();
      dispatch(authSucceeded(user));
    },
    [dispatch]
  );

  const logout = useCallback(async () => {
    try {
      await logoutRequest();
    } catch {
      // /api/auth/logout only clears the legacy demo-scaffold session cookie
      // (unused by the real backend-authenticated flow) — never let it block
      // the real cleanup below, which is what actually ends the session.
    } finally {
      clearBackendSession();
      dispatch(authCleared());
      // Every cached query (dashboard, course detail, quizzes, submissions, grades, ...)
      // is keyed on data scope, not on user id, and the QueryClient is a module-level
      // singleton — without this, a different account logging in in the same tab would
      // render this user's cached progress/completion data before the first refetch.
      getQueryClient().clear();
    }
  }, [dispatch]);

  const updateUserName = useCallback(
    (name) => {
      if (!user) return;
      dispatch(setAuthUser({ ...user, name }));
    },
    [dispatch, user]
  );

  /**
   * Records that this account has become an advisor, in Redux and in the user
   * cookie so a reload keeps it.
   *
   * `isAdvisor` is captured when the session is created, so a flag granted
   * afterwards — approving an advisor application, or an admin ticking the box
   * in Admin → Teachers — is invisible here until the next sign-in. Only ever
   * called once the server has said the application is approved, and only ever
   * turns it on; `markSessionAsAdvisor` is a no-op when there is nothing to
   * change, so calling this twice costs nothing.
   */
  const grantAdvisorAccess = useCallback(() => {
    if (!user || user.isAdvisor) return;
    const updated = markSessionAsAdvisor();
    if (updated) dispatch(setAuthUser(updated));
  }, [dispatch, user]);

  return {
    ...auth,
    user,
    isAuthenticated,
    role,
    isStudent,
    isFaculty,
    isAdmin: role === AUTH_ROLES.ADMIN,
    isStudentSession:
      isAuthenticated && (role === AUTH_ROLES.STUDENT || !role),
    isFacultySession: isAuthenticated && role === AUTH_ROLES.FACULTY,
    login,
    loginStudent,
    loginFaculty,
    loginGoogle,
    signup,
    adoptSession,
    logout,
    refreshSession,
    updateUserName,
    grantAdvisorAccess,
  };
}
