import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App'
import './index.css'

interface ErrorBoundaryState {
  hasError: boolean
  error: Error | null
}

class RootErrorBoundary extends React.Component<{ children: React.ReactNode }, ErrorBoundaryState> {
  constructor(props: { children: React.ReactNode }) {
    super(props)
    this.state = { hasError: false, error: null }
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, error }
  }

  componentDidCatch(error: Error, errorInfo: React.ErrorInfo) {
    console.error('AEGIS UI CRASH PREVENTED BY ROOT ERROR BOUNDARY:', error, errorInfo)
  }

  render() {
    if (this.state.hasError) {
      return (
        <div style={{
          minHeight: '100vh',
          backgroundColor: '#030712',
          color: '#f8fafc',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          fontFamily: 'monospace',
          padding: '24px',
          textAlign: 'center'
        }}>
          <div style={{
            maxWidth: '620px',
            background: 'rgba(15, 23, 42, 0.85)',
            border: '1px solid rgba(6, 182, 212, 0.35)',
            borderRadius: '16px',
            padding: '32px',
            boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.6)',
            backdropFilter: 'blur(16px)'
          }}>
            <div style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '8px',
              padding: '4px 12px',
              borderRadius: '9999px',
              backgroundColor: 'rgba(244, 63, 94, 0.15)',
              border: '1px solid rgba(244, 63, 94, 0.3)',
              color: '#f43f5e',
              fontSize: '11px',
              fontWeight: 700,
              textTransform: 'uppercase',
              letterSpacing: '0.1em',
              marginBottom: '16px'
            }}>
              <span style={{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: '#f43f5e' }}></span>
              AEGIS-PRIME // KERNEL RUNTIME FAULT
            </div>
            <h1 style={{ color: '#06b6d4', fontSize: '22px', fontWeight: 800, marginBottom: '12px', letterSpacing: '-0.02em' }}>
              Interface Interception Triggered
            </h1>
            <p style={{ color: '#94a3b8', fontSize: '13px', lineHeight: '1.6', marginBottom: '20px' }}>
              The sovereign error boundary prevented a blank screen fault. You can reload the workstation or clear session storage to resume sovereign operations.
            </p>
            <pre style={{
              background: '#090d16',
              padding: '14px',
              borderRadius: '10px',
              color: '#f43f5e',
              fontSize: '12px',
              overflowX: 'auto',
              textAlign: 'left',
              marginBottom: '24px',
              border: '1px solid rgba(244, 63, 94, 0.25)',
              lineHeight: '1.5'
            }}>
              {this.state.error?.message || 'Unknown runtime error'}
            </pre>
            <div style={{ display: 'flex', gap: '12px', justifyContent: 'center' }}>
              <button
                type="button"
                onClick={() => {
                  try {
                    sessionStorage.clear()
                  } catch {}
                  window.location.href = '/'
                }}
                style={{
                  background: 'linear-gradient(135deg, #0891b2 0%, #4f46e5 100%)',
                  color: '#ffffff',
                  border: 'none',
                  padding: '11px 22px',
                  borderRadius: '12px',
                  cursor: 'pointer',
                  fontWeight: 600,
                  fontSize: '13px',
                  boxShadow: '0 10px 15px -3px rgba(6, 182, 212, 0.25)'
                }}
              >
                Reload Aegis Workstation →
              </button>
              <button
                type="button"
                onClick={() => {
                  try {
                    localStorage.removeItem('aegis_skip_intro')
                    sessionStorage.clear()
                  } catch {}
                  window.location.href = '/?action=reset'
                }}
                style={{
                  background: 'rgba(255, 255, 255, 0.08)',
                  color: '#cbd5e1',
                  border: '1px solid rgba(255, 255, 255, 0.2)',
                  padding: '11px 22px',
                  borderRadius: '12px',
                  cursor: 'pointer',
                  fontWeight: 600,
                  fontSize: '13px'
                }}
              >
                Reset to Gateway
              </button>
            </div>
          </div>
        </div>
      )
    }

    return this.props.children
  }
}

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <RootErrorBoundary>
      <App />
    </RootErrorBoundary>
  </React.StrictMode>,
)

