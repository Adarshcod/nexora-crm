# Nexora CRM frontend

Next.js 16, React 19, Tailwind CSS 4, shadcn/ui, TanStack Query, and Zustand.

```bash
npm ci
$env:NEXT_PUBLIC_API_URL="http://localhost:8000"
npm run dev
```

The production image uses Next.js standalone output. Build-time
`NEXT_PUBLIC_API_URL` must be reachable by the end user's browser.
