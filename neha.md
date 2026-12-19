# JingleVerse — Member 1 Frontend Checklist

**Member 1:** Frontend Developer  
**Role:** Frontend UI, React application, navigation, API client preparation and user experience  
**Branch:** `feature/frontend`  
**Repository:** [JingleVerse](https://github.com/vinith2431/JingleVerse)

## 1. File checklist

### Application setup
- [x] `frontend/src/App.tsx` – Configured application routes.
- [x] `frontend/src/main.tsx` – Application entry point and BrowserRouter setup.
- [x] `frontend/src/api/types.ts` – Defined TypeScript API request and response types.
- [x] `frontend/src/api/mockClient.ts` – Created mock API functions for room operations.

### Frontend pages
- [x] `frontend/src/pages/Login.tsx`
- [x] `frontend/src/pages/Register.tsx`
- [x] `frontend/src/pages/CreateRoom.tsx`
- [x] `frontend/src/pages/JoinRoom.tsx`
- [x] `frontend/src/pages/Room.tsx`
- [x] `frontend/src/pages/Activities.tsx`
- [x] `frontend/src/pages/Warmup.tsx`
- [x] `frontend/src/pages/Trivia.tsx`
- [x] `frontend/src/pages/SharedTree.tsx`
- [x] `frontend/src/pages/Planning.tsx`

### Styling and configuration
- [x] Created page-specific CSS files for frontend styling.
- [x] Added visual layouts and reusable styling for the application pages.
- [x] Configured frontend dependencies and development environment using Vite.

## 2. Files and functions

### 2.1 App.tsx
- Configures the main React application.
- Defines routes for the different frontend pages.
- Supports navigation between application screens.

### 2.2 main.tsx
- Acts as the entry point of the React application.
- Renders the application using React.
- Uses BrowserRouter for client-side navigation.

### 2.3 Login.tsx
- Provides the login interface.
- Collects user login information.
- Provides navigation to the registration page.

### 2.4 Register.tsx
- Provides the user registration interface.
- Collects the required registration details.
- Supports navigation to the login page.

### 2.5 CreateRoom.tsx
- Provides the room creation interface.
- Accepts the host name and party vibe.
- Uses the mock room creation function.
- Navigates to the room page after room creation.

### 2.6 JoinRoom.tsx
- Provides the interface for joining an existing room.
- Accepts the invitation code and guest name.
- The interface is prepared; connection to the mock join function is pending.

### 2.7 Room.tsx
- Displays the room interface.
- Shows room information and participant-related UI.
- Provides room interaction controls and navigation to activities.

### 2.8 Activities.tsx
- Displays the available party activities.
- Provides navigation to different activity pages.

### 2.9 Warmup.tsx
- Provides the warm-up activity interface.
- Displays the activity content and interaction layout.

### 2.10 Trivia.tsx
- Provides the trivia game interface.
- Displays quiz-related content and controls.

### 2.11 SharedTree.tsx
- Provides the shared Christmas tree interface.
- Displays the shared decoration experience.

### 2.12 Planning.tsx
- Provides the party planning interface.
- Organizes the planning-related frontend content.

### 2.13 api/types.ts
- Defines TypeScript interfaces for API requests and responses.
- Defines room phase and party vibe types.
- Defines participant and room state structures.

### 2.14 api/mockClient.ts
- Implements mock room creation and joining functions.
- Stores room information in an in-memory Map.
- Provides a function to retrieve mock room information.

**Note:** The mock client is for frontend development and demonstration. It does not provide persistent storage or real cross-device multiplayer functionality. Backend integration is required for that.

### 2.15 CSS files
- Provide page-specific styling.
- Define layouts, colours, spacing, buttons and responsive visual elements.
- Maintain a consistent visual experience across frontend pages.

## 3. Functionality checklist

- [x] React application setup.
- [x] Frontend route configuration.
- [x] Login page interface.
- [x] Registration page interface.
- [x] Navigation between login and registration.
- [x] Room creation interface.
- [x] Mock room creation functionality.
- [x] Room joining interface.
- [x] Room display interface.
- [x] Party activities interface.
- [x] Warm-up activity interface.
- [x] Trivia interface.
- [x] Shared Christmas tree interface.
- [x] Party planning interface.
- [x] TypeScript API type definitions.
- [x] Mock API client preparation.
- [x] Page-specific styling.

## 4. Release checklist

- [x] Frontend development completed for the listed pages.
- [x] Changes maintained in the `feature/frontend` branch.
- [x] Frontend changes committed to Git.
- [x] Frontend changes pushed to the GitHub remote repository.
- [x] Production build verified successfully.

## 5. Run all frontend tests

Navigate to the frontend directory:

```powershell
cd C:\Users\NEHA\OneDrive\Desktop\JingleVerse\frontend
```

Run the production build:

```powershell
npm.cmd run build
```

Start the frontend development server:

```powershell
npm.cmd run dev
```

Open the application in the browser:

```text
http://localhost:5173/
```

**Build verification:** The frontend production build completed successfully using Vite and TypeScript.

**Note:** The commands above verify the build and run the development server. They do not represent a separate automated test suite.
