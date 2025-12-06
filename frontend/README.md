# Frontend ReadMe

This is the frontend of the agisit25-g3 instant messaging application.

## 🎨 Technology Stack

- **React 19** + **TypeScript** (UI & type safety)
- **Vite** (fast dev/build)
- **Tailwind CSS** (utility styling)
- **Shadcn/ui** & **Radix UI** (UI components)
- **React Router** (routing)
- **React Hook Form** (form state)
- **Zod** (form/schema validation)
- **Lucide React** (icons)
- **React Query** (data fetching/cache)
- **ESLint** (code quality)

## 🚀 Quick Start (Docker)

The frontend is containerized and runs as part of the full application:

```bash
docker-compose up --build
```

**Access the application:**
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000

## 🔧 Development

### Local Development

1. Install dependencies:

   ```bash
   npm install
   ```

2. Start the development server:

   ```bash
   npm run dev
   ```

3. Open [http://localhost:5173](http://localhost:5173) in your browser.

### Production Build

```bash
npm run build
```

## 🐳 Containerized Deployment

The frontend is served via **Nginx** in a Docker container with:

### Multi-Stage Build
- **Stage 1**: Node.js build environment for React app compilation
- **Stage 2**: Lightweight Nginx production server

### Nginx Configuration
- **React Router Support**: Client-side routing with fallback to `index.html`
- **API Proxy**: `/api/*` requests forwarded to backend gateway
- **WebSocket Proxy**: `/ws/*` connections forwarded for real-time messaging
- **Security Headers**: XSS protection, content type options, frame options
- **Gzip Compression**: Optimized asset delivery

### Container Details
- **Base Image**: `nginx:alpine` (production stage)
- **Port**: 80 (internal) → 3000 (host)
- **Health Check**: Built-in endpoint monitoring
- **Build Context**: Multi-stage optimization for smaller image size

## 🔗 API Integration

The frontend communicates with the backend through:

- **HTTP API**: RESTful endpoints via `/api/*` proxy
- **WebSocket**: Real-time messaging via `/ws/*` proxy
- **Environment Variables**: `REACT_APP_API_URL` for API base URL

## 📁 Project Structure

```
frontend/
├── src/
│   ├── components/          # React components
│   │   ├── ui/             # Shadcn/ui components
│   │   ├── ChatArea.tsx    # Main chat interface
│   │   ├── ChatSidebar.tsx # Chat list sidebar
│   │   └── ...
│   ├── contexts/           # React contexts (Auth, etc.)
│   ├── hooks/              # Custom React hooks
│   ├── services/           # API service layer
│   ├── pages/              # Route components
│   └── lib/                # Utility functions
├── public/                 # Static assets
├── Dockerfile              # Container configuration
├── nginx.conf              # Nginx server configuration
└── package.json            # Dependencies and scripts
```

## 🛠️ Available Scripts

- `npm run dev` - Start development server
- `npm run build` - Build for production
- `npm run preview` - Preview production build
- `npm run lint` - Run ESLint

## 🔧 Configuration

### Environment Variables
- `REACT_APP_API_URL` - Backend API base URL (default: http://localhost:8000)

### Vite Configuration
- Development server on port 5173
- Hot module replacement enabled
- TypeScript support configured

### Tailwind CSS
- Utility-first CSS framework
- Custom theme configuration
- Responsive design utilities
