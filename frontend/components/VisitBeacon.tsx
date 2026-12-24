"use client";

import { useEffect } from "react";

/** 관심도에 쓰는 방문 수. 서버가 하루에 한 사람당 한 번만 센다. */
export default function VisitBeacon({ id }: { id: string }) {
  useEffect(() => {
    void fetch(`/api/analyses/${id}/visit`, { method: "POST", keepalive: true }).catch(() => {});
  }, [id]);
  return null;
}
