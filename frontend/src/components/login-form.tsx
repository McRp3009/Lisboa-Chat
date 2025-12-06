import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { cn } from "@/lib/utils"
import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useAuth } from "@/contexts/AuthContext"
import { authService } from "@/services/authService"
import { toast } from "@/hooks/use-toast"
import { RegisterForm } from "./register-form";
import { Dialog, DialogContent, DialogTitle } from "@/components/ui/dialog"
import { VisuallyHidden } from "@radix-ui/react-visually-hidden";

export function LoginForm({
  className,
  ...props
}: React.ComponentPropsWithoutRef<"div">) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  
  const { login } = useAuth();
  const navigate = useNavigate();

  const [showRegister, setShowRegister] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!email || !password) {
      toast({
        title: "Error",
        description: "Please fill in all fields",
        variant: "destructive",
      });
      return;
    }

    try {
      setIsLoading(true);
      await login({ email, password });
      
      toast({
        title: "Success",
        description: "Welcome back!",
      });
      
      navigate('/');
    } catch (error) {
      toast({
        title: "Login Failed",
        description: error instanceof Error ? error.message : "Invalid credentials",
        variant: "destructive",
      });
    } finally {
      setIsLoading(false);
    }
  };

  const handleForgotPassword = async () => {
    if (!email) {
      toast({
        title: "Error",
        description: "Please enter your email first",
        variant: "destructive",
      });
      return;
    }

    try {
      await authService.forgotPassword(email);
      toast({
        title: "Email Sent",
        description: "MOCK NOTIFICATION: Check your inbox for password reset instructions (not implemented)",
      });
    } catch (error) {
      toast({
        title: "Error",
        description: error instanceof Error ? error.message : "Failed to send reset email",
        variant: "destructive",
      });
    }
  };

  return (
    <div className={cn("flex flex-col gap-6", className)} {...props}>
      <Card className="bg-chat-background border-border">
        <CardHeader className="text-center">
          <CardTitle className="text-xl text-foreground">Welcome to Lisboa Chat!</CardTitle>
          <CardDescription className="text-muted-foreground">
            Sign in to your account
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit}>
            <div className="grid gap-6">
              <div className="grid gap-2">
                <Label htmlFor="email" className="text-foreground">Email</Label>
                <Input
                  id="email"
                  type="email"
                  placeholder="Email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  className="bg-input border-border text-foreground placeholder:text-muted-foreground"
                />
              </div>
              <div className="grid gap-2">
                <div className="flex items-center">
                  <Label htmlFor="password" className="text-foreground">Password</Label>
                  <button
                    type="button"
                    className="ml-auto text-sm underline-offset-4 hover:underline text-accent"
                    onClick={handleForgotPassword}
                  >
                    Forgot your password?
                  </button>
                </div>
                <Input 
                  id="password" 
                  type="password" 
                  placeholder="Password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required 
                  className="bg-input border-border text-foreground placeholder:text-muted-foreground"
                />
              </div>
              <Button 
                type="submit" 
                className="w-full bg-primary hover:bg-primary-hover text-primary-foreground"
                disabled={isLoading}
              >
                {isLoading ? "Signing in..." : "Login"}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
      
      <div className="text-balance text-center text-xs text-muted-foreground">
        <span className="text-muted-foreground">Don&apos;t have an account? </span>
        <button
          type="button"
          className="underline underline-offset-4 text-accent hover:text-accent/80"
          onClick={() => setShowRegister(true)}
        >
          Sign up
        </button>
      </div>
      
      <div className="text-balance text-center text-xs text-muted-foreground">
        By clicking continue, you agree to our{" "}
        <button
          type="button"
          className="underline underline-offset-4 hover:text-accent"
          onClick={() => toast({
            title: "Feature not supported",
            description: "Terms of Service is not yet supported",
          })}
        >
          Terms of Service
        </button>{" "}
        and{" "}
        <button
          type="button"
          className="underline underline-offset-4 hover:text-accent"
          onClick={() => toast({
            title: "Feature not supported",
            description: "Privacy Policy is not yet supported",
          })}
        >
          Privacy Policy
        </button>
        .
      </div>

      {/* Register Modal */}
      <Dialog open={showRegister} onOpenChange={setShowRegister}>
        <DialogContent>
          <DialogTitle>
            <VisuallyHidden>Sign Up</VisuallyHidden>
          </DialogTitle>
          <RegisterForm onClose={() => setShowRegister(false)} />
        </DialogContent>
      </Dialog>
    </div>
  )
}