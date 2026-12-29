import { API_BASE } from '../demo'
import { getDemoFile, isPublicDemo } from '../publicDemo'

const CONNECTION_ERROR = 'La aplicación no responde. Comprueba que el contenedor sigue en marcha.'

/** Error con un mensaje que se puede mostrar tal cual. */
export class ApiError extends Error {}

export async function request<Result>(path: string, options?: RequestInit): Promise<Result> {
  const response = await send(path, options)
  if (response.status === 204) {
    return undefined as Result
  }
  return (await response.json()) as Result
}

export function requestJson<Result>(
  path: string,
  method: 'POST' | 'PATCH' | 'PUT',
  body: unknown,
): Promise<Result> {
  return request<Result>(path, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

async function send(path: string, options?: RequestInit): Promise<Response> {
  let response: Response
  try {
    response = await fetch(isPublicDemo ? getDemoFile(path) : `${API_BASE}${path}`, options)
  } catch {
    throw new ApiError(CONNECTION_ERROR)
  }
  if (!response.ok) {
    throw new ApiError(await readErrorMessage(response))
  }
  return response
}

async function readErrorMessage(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: unknown }
    if (typeof body.detail === 'string') {
      return body.detail
    }
  } catch {
    // La respuesta no es JSON: se usa el mensaje general.
  }
  return `No se ha podido completar la acción (error ${response.status}).`
}
