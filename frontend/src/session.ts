import { CognitoAuth } from 'amazon-cognito-identity-js'

export const demo = import.meta.env.DEV && import.meta.env.MODE === 'demo'

const base = demo
  ? 'http://127.0.0.1:8000'
  : import.meta.env.VITE_API_BASE_URL ||
    'https://7ohpc8uuy4.execute-api.ap-southeast-2.amazonaws.com'
export const auth = new CognitoAuth(
  {
    userPoolId:
      import.meta.env.VITE_COGNITO_USER_POOL_ID || 'ap-southeast-2_ZT4QshmQv',
    clientId:
      import.meta.env.VITE_COGNITO_CLIENT_ID || '6cgq11tbi4gahtis24i0npcc71',
  },
  {
    async getItem(k) {
      return sessionStorage.getItem(k)
    },
    async setItem(k, v) {
      sessionStorage.setItem(k, v)
    },
    async removeItem(k) {
      sessionStorage.removeItem(k)
    },
  },
  false,
)
export async function identity() {
  if (demo) return sessionStorage.getItem('demoUser')
  return (await auth.fetchAuthSession()).tokens?.accessToken.toString()
}

export type Room = {
  roomId: string
  name: string
  version: number
  selfId: string
  hostId: string
  phase: string
  phaseId: number
  phaseEndsAtMs: number | null
  serverNowMs: number
  members: { id: string; displayName: string; vibe: string | null }[]
  myVibe: string | null
  eligibleCount: number
  answeredCount: number
  myAnswer: number | null
  canStart: boolean
  canAdvance: boolean
  canRespond: boolean
  canAddOrnament: boolean
  myOrnamentSubmitted: boolean
  current: null | {
    prompt: string
    options: string[]
    number?: number
    total?: number
  }
  reveal: null | {
    correctIndex?: number
    explanation?: string
    counts: number[]
  }
  plan: null | {
    source: string
    tone: string
    warmupTitle: string
    quizTitle: string
    ornamentPrompt: string
  }
  scores: { memberId: string; displayName: string; points: number }[]
  ornaments: {
    memberId: string
    displayName: string
    color: string
    sharedText: string | null
  }[]
}
export class Expired extends Error {}
export async function api<T = Room>(
  path: string,
  body?: object,
): Promise<{ room: T; inviteToken?: string }> {
  const token = await identity()
  if (!token) throw new Expired()
  const headers = new Headers()
  if (demo) headers.set('X-Demo-User', token)
  else headers.set('Authorization', 'Bearer ' + token)
  if (body) headers.set('Content-Type', 'application/json')
  const res = await fetch(base + path, {
    method: body ? 'POST' : 'GET',
    headers,
    body: JSON.stringify(body),
    cache: 'no-store',
    signal: AbortSignal.timeout(30000),
  })
  if (res.status === 401) throw new Expired()
  const result = await res.json()
  if (!res.ok || !result.ok || !result.room)
    throw new Error(
      result.error?.message || 'Room unavailable. Check your invitation.',
    )
  return result
}
