/** Indica si la API responde. Cualquier fallo de red cuenta como «no». */
export async function isApiAvailable(): Promise<boolean> {
  try {
    const response = await fetch('/api/health')
    return response.ok
  } catch {
    return false
  }
}
