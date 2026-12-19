
export type RoomPhase =
  | 'LOBBY'
  | 'PLANNING'
  | 'WARMUP'
  | 'QUIZ_QUESTION'
  | 'QUIZ_REVEAL'
  | 'ORNAMENTS'
  | 'COMPLETE'

export type PartyVibe = 'cozy' | 'playful' | 'competitive'

export interface CreateRoomRequest {
  hostName: string
  vibe: PartyVibe
}

export interface CreateRoomResponse {
  roomId: string
  inviteCode: string
  hostId: string
}

export interface JoinRoomRequest {
  inviteCode: string
  guestName: string
}

export interface JoinRoomResponse {
  roomId: string
  inviteCode: string
  guestId: string
}

export interface RoomParticipant {
  id: string
  name: string
  isHost: boolean
}

export interface RoomState {
  roomId: string
  inviteCode: string
  phase: RoomPhase
  vibe: PartyVibe
  participants: RoomParticipant[]
  version: number
}

export interface ApiError {
  message: string
}
