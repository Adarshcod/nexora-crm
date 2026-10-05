import type { Metadata } from "next"
import "./globals.css"

import QueryProvider from "@/providers/QueryProvider"
import ToasterProvider from "@/providers/ToasterProvider"
import { PwaRegister } from "@/components/PwaRegister"

export const metadata: Metadata = {
  title: {
    default: "Nexora CRM",
    template: "%s · Nexora CRM",
  },
  description: "A focused customer relationship workspace for modern revenue teams.",
  manifest: "/manifest.webmanifest",
  applicationName: "Nexora CRM",
  appleWebApp: { capable: true, title: "Nexora CRM", statusBarStyle: "black-translucent" },
  icons: {
    icon: [{ url: "/icon.svg", type: "image/svg+xml" }],
    shortcut: "/icon.svg",
  },
}

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">
        <PwaRegister />
        <QueryProvider>
          <ToasterProvider />
          {children}
        </QueryProvider>
      </body>
    </html>
  )
}
