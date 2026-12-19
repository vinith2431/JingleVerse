
import type {
  CreateRoomRequest,
  CreateRoomResponse,
  JoinRoomRequest,
  JoinRoomResponse,
  RoomState,
} from './types'

const rooms = new Map<string, RoomState>()

function generateId(): string {
  return crypto.randomUUID()
}

export async function createRoom(
  request: CreateRoomRequest,
): Promise<CreateRoomResponse> {
  const roomId = generateId()
  const hostId = generateId()
  const inviteCode = Math.random().toString(36).slice(2, 8).toUpperCase()

  const room: RoomState = {
    roomId,
    inviteCode,
    phase: 'LOBBY',
    vibe: request.vibe,
    version: 1,
    participants: [
      {
        id: hostId,
        name: request.hostName,
        isHost: true,
      },
    ],
  }

  rooms.set(inviteCode, room)

  return {
    roomId,
    inviteCode,
    hostId,
  }
}

export async function joinRoom(
  request: JoinRoomRequest,
): Promise<JoinRoomResponse> {
  const room = rooms.get(request.inviteCode.toUpperCase())

  if (!room) {
    throw new Error('Room not found. Please check the invite code.')
  }

  const guestId = generateId()

  room.participants.push({
    id: guestId,
    name: request.guestName,
    isHost: false,
  })

  room.version += 1

  return {
    roomId: room.roomId,
    inviteCode: room.inviteCode,
    guestId,
  }
}

export async function getMockRoom(
  inviteCode: string,
): Promise<RoomState> {
  const room = rooms.get(inviteCode.toUpperCase())

  if (!room) {
    throw new Error('Room not found.')
  }

  return { ...room, participants: [...room.participants] }
}
