"use client";

import ReduxProvider from "./ReduxProvider";
import AuthProvider from "./AuthProvider";
import QueryProvider from "./QueryProvider";
import Toaster from "@/components/ui/Toaster";
import CookieConsent from "@/components/layout/CookieConsent";

export default function AppProviders({ children }) {
  return (
    <QueryProvider>
      <ReduxProvider>
        <AuthProvider>
          {children}
          {/* One payment dialog for the whole app — see the component. */}
          <CookieConsent />
          <Toaster />
        </AuthProvider>
      </ReduxProvider>
    </QueryProvider>
  );
}
