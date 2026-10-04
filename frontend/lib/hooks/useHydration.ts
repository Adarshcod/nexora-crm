"use client"

import { useSyncExternalStore } from "react"

export function useHydration() {
  return useSyncExternalStore(
    () => () => undefined,
    () => true,
    () => false,
  )
}
