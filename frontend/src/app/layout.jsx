import "./globals.css";
import { Inter } from "next/font/google";
import AppProviders from "@/providers/AppProviders";

// The one family the whole product is set in. `--font-inter` is what
// `globals.css` points `--font-sans`, `--` and `--` at, so
// every `font-*` utility in the app resolves here — see the type block there.
//
// Playfair Display and Space Grotesk used to be loaded beside it. Neither was
// ever referenced by a single class or token, so both were two font downloads
// per page load for nothing.
const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

export const metadata = {
  title: "Cool Nerdz",
  description: "Elite Masterminds Life Education LMS",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en" className={inter.variable}>
      {/* No background here. A background on <body> propagates to the browser
          canvas, so the `bg-porcelain` this used to carry painted the old
          cream design system into the overscroll strip above and below every
          cobalt page. The canvas colour now follows the page, on <html>, from
          the `data-page-skin` SiteShell sets — see globals.css. */}
      <body
        className={`${inter.className} antialiased overflow-x-hidden text-ink`}
        suppressHydrationWarning
      >
        <AppProviders>{children}</AppProviders>
      </body>
    </html>
  );
}
