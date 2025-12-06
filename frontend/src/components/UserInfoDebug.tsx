import { useState } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { Button } from '@/components/ui/button';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';

export const UserInfoDebug = () => {
  const [isOpen, setIsOpen] = useState(false);
  const { user, isAuthenticated, isLoading, error } = useAuth();

  const toggleDebug = () => {
    setIsOpen(!isOpen);
  };

  if (!isOpen) {
    return (
      <Button
        onClick={toggleDebug}
        className="fixed bottom-16 left-4 z-50 bg-blue-600 hover:bg-blue-700 text-white shadow-lg"
        size="sm"
      >
        👤 Get User Info
      </Button>
    );
  }

  return (
    <div 
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50"
      onClick={toggleDebug}
    >
      <div 
        className="w-[600px] max-h-[90vh] overflow-y-auto"
        onClick={(e) => e.stopPropagation()}
      >
        <Card className="bg-chat-background border-border shadow-xl">
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-lg text-foreground">User Debug Info</CardTitle>
              <CardDescription className="text-muted-foreground">
                Auth context data for backend testing
              </CardDescription>
            </div>
            <Button
              onClick={toggleDebug}
              variant="ghost"
              size="sm"
              className="text-muted-foreground hover:text-foreground"
            >
              ✕
            </Button>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          {/* Authentication Status */}
          <div>
            <h4 className="text-sm font-medium text-foreground mb-2">Authentication Status</h4>
            <div className="space-y-2">
              <div className="flex items-center gap-2">
                <span className="text-xs text-muted-foreground">isAuthenticated:</span>
                <Badge variant={isAuthenticated ? "default" : "secondary"}>
                  {isAuthenticated ? "✅ True" : "❌ False"}
                </Badge>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-xs text-muted-foreground">isLoading:</span>
                <Badge variant={isLoading ? "default" : "secondary"}>
                  {isLoading ? "⏳ True" : "✅ False"}
                </Badge>
              </div>
              {error && (
                <div className="flex items-center gap-2">
                  <span className="text-xs text-muted-foreground">error:</span>
                  <Badge variant="destructive">{error}</Badge>
                </div>
              )}
            </div>
          </div>

          {/* User Data */}
          <div>
            <h4 className="text-sm font-medium text-foreground mb-2">User Data</h4>
            {user ? (
              <div className="space-y-2">
                <div className="bg-input/50 p-3 rounded-lg">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="text-xs text-muted-foreground">user.id:</span>
                      <code className="text-xs bg-secondary px-2 py-1 rounded text-foreground">
                        {user.id}
                      </code>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="text-xs text-muted-foreground">user.email:</span>
                      <code className="text-xs bg-secondary px-2 py-1 rounded text-foreground">
                        {user.email}
                      </code>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="text-xs text-muted-foreground">user.name:</span>
                      <code className="text-xs bg-secondary px-2 py-1 rounded text-foreground">
                        {user.name}
                      </code>
                    </div>
                  </div>
                </div>
              </div>
            ) : (
              <Badge variant="secondary">No user data</Badge>
            )}
          </div>

          {/* Token Info */}
          <div>
            <h4 className="text-sm font-medium text-foreground mb-2">Token Info</h4>
            <div className="bg-input/50 p-3 rounded-lg">
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span className="text-xs text-muted-foreground">localStorage token:</span>
                  <Badge variant={localStorage.getItem('token') ? "default" : "secondary"}>
                    {localStorage.getItem('token') ? "✅ Present" : "❌ Missing"}
                  </Badge>
                </div>
                {localStorage.getItem('token') && (
                  <div className="mt-2">
                    <span className="text-xs text-muted-foreground">Token preview:</span>
                    <code className="text-xs bg-secondary px-2 py-1 rounded text-foreground block mt-1 break-all">
                      {localStorage.getItem('token')?.substring(0, 30)}...
                    </code>
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Usage Examples */}
          <div>
            <h4 className="text-sm font-medium text-foreground mb-2">Backend Usage Examples</h4>
            <div className="bg-input/50 p-3 rounded-lg">
              <div className="space-y-2 text-xs">
                <div>
                  <span className="text-muted-foreground">Access user ID:</span>
                  <code className="block bg-secondary px-2 py-1 rounded text-foreground mt-1">
                    const {`{ user }`} = useAuth();<br/>
                    const userId = user?.id;
                  </code>
                </div>
                <div>
                  <span className="text-muted-foreground">API call with user ID:</span>
                  <code className="block bg-secondary px-2 py-1 rounded text-foreground mt-1">
                    fetch(`/api/users/${user?.id}/data`)
                  </code>
                </div>
                <div>
                  <span className="text-muted-foreground">Check if authenticated:</span>
                  <code className="block bg-secondary px-2 py-1 rounded text-foreground mt-1">
                    const {`{ isAuthenticated }`} = useAuth();
                  </code>
                </div>
              </div>
            </div>
          </div>
        </CardContent>
        </Card>
      </div>
    </div>
  );
};
