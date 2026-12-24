/** 내가 요청한 분석의 주소만 이 브라우저에 남긴다. 결과는 서버에 있다. */
const KEY = "commentmap:mine";
const MAX = 20;
const EVENT = "commentmap:mine";

export type Mine = { id: string; label: string; at: string };

export function parseMine(raw: string | null): Mine[] {
  try {
    const value: unknown = JSON.parse(raw ?? "[]");
    if (!Array.isArray(value)) return [];
    return value.filter((v): v is Mine => typeof v?.id === "string" && typeof v?.label === "string" && typeof v?.at === "string");
  } catch {
    return [];
  }
}

const read = () => {
  try {
    return localStorage.getItem(KEY);
  } catch {
    return null; // 저장소를 막아 둔 브라우저
  }
};

function write(items: Mine[]) {
  try {
    localStorage.setItem(KEY, JSON.stringify(items.slice(0, MAX)));
  } catch {
    return;
  }
  window.dispatchEvent(new Event(EVENT));
}

export const addMine = (item: Mine) => write([item, ...parseMine(read()).filter((m) => m.id !== item.id)]);
export const removeMine = (id: string) => write(parseMine(read()).filter((m) => m.id !== id));

export const mineStore = {
  subscribe(cb: () => void) {
    window.addEventListener(EVENT, cb);
    window.addEventListener("storage", cb);
    return () => {
      window.removeEventListener(EVENT, cb);
      window.removeEventListener("storage", cb);
    };
  },
  snapshot: read,
  serverSnapshot: () => null,
};
