"use client";

import { useEffect } from "react";
import { PALETTE_COOKIE } from "@/lib/palette";

export default function RememberPalette({ id }: { id: string }) {
  useEffect(() => {
    document.cookie = `${PALETTE_COOKIE}=${id}; path=/; max-age=2592000; samesite=lax`;
  }, [id]);
  return null;
}
