import type { MetadataRoute } from "next"

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "Nexora CRM",
    short_name: "Nexora",
    description: "A secure, multi-company customer relationship workspace.",
    start_url: "/dashboard",
    display: "standalone",
    background_color: "#f7f8fc",
    theme_color: "#10142f",
    orientation: "any",
    icons: [
      { src: "/nexora-logo-concept.png", sizes: "1024x1024", type: "image/png", purpose: "any" },
      { src: "/nexora-logo-concept.png", sizes: "1024x1024", type: "image/png", purpose: "maskable" },
    ],
  }
}
