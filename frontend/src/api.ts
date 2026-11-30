export async function getJson<T>(name: string): Promise<T | null> {
  try {
    const r = await fetch(`/data/${name}.json`, { cache: "no-cache" });
    if (!r.ok) return null;
    const ct = r.headers.get("content-type") ?? "";
    if (!ct.includes("json")) return null;
    return (await r.json()) as T;
  } catch {
    return null;
  }
}
