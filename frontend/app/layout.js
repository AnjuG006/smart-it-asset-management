import Nav from "@/components/Nav";
import { ToastProvider } from "@/components/Toast";
import "./globals.css";

export const metadata = { title: "TechTrack — IT Asset & Subscription Management" };

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>
        <ToastProvider>
          <Nav />
          <main>{children}</main>
        </ToastProvider>
      </body>
    </html>
  );
}
