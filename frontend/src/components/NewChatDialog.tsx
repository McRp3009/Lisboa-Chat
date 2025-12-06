import { Plus, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";
import {
  Sheet,
  SheetClose,
  SheetContent,
  SheetDescription,
  SheetFooter,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet";
import { useNewChat } from "@/hooks/useNewChat";
import type { Conversation } from "@/services/chatService";

interface NewChatDialogProps {
  open: boolean;
  onOpenChange: (open: boolean, conversation?: Conversation | null) => void;
}

export const NewChatDialog = ({ open, onOpenChange }: NewChatDialogProps) => {
  const {
    emails,
    emailErrors,
    groupName,
    groupNameError,
    isGroupConversation,
    canSubmit,
    handleEmailChange,
    handleGroupNameChange,
    addEmailField,
    removeEmailField,
    resetForm,
    submitNewChat,
  } = useNewChat();

  const handleSubmit = async () => {
    const conversation = await submitNewChat();
    // TODO : add to chat list and select conversation
    if (conversation) {
      onOpenChange(false, conversation);
    }
  };

  const handleCancel = () => {
    resetForm();
    onOpenChange(false, null);
  };

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent className="w-[400px] sm:w-[540px]">
        <SheetHeader>
          <SheetTitle>Start New Conversation</SheetTitle>
          <SheetDescription>
            Enter email addresses to start a new conversation. Add multiple emails for group chats, or single for a DM
          </SheetDescription>
        </SheetHeader>

        <div className="py-6 space-y-4">
          <div className="space-y-2">
            <Label htmlFor="emails">Email addresses</Label>
            <div className="space-y-3">
              {emails.map((email, index) => (
                <div key={index} className="flex items-center space-x-2">
                  <div className="flex-1">
                    <Input
                      id={`email-${index}`}
                      type="email"
                      placeholder="Enter email address"
                      value={email}
                      onChange={(e) => handleEmailChange(index, e.target.value)}
                      className={emailErrors[index] ? "border-destructive" : ""}
                    />
                    {emailErrors[index] && (
                      <p className="text-sm text-destructive mt-1">
                        {emailErrors[index]}
                      </p>
                    )}
                  </div>
                  {emails.length > 1 && (
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon"
                      onClick={() => removeEmailField(index)}
                      className="h-10 w-10 text-muted-foreground hover:text-destructive"
                    >
                      <X className="h-4 w-4" />
                    </Button>
                  )}
                </div>
              ))}
            </div>
          </div>

          <Button
            type="button"
            variant="outline"
            onClick={addEmailField}
            className="w-full"
          >
            <Plus className="h-4 w-4 mr-2" />
            Add another participant
          </Button>

          {isGroupConversation && (
            <>
              <Separator className="my-4" />
              <div className="space-y-2">
                <Label htmlFor="group-name">Group Name</Label>
                <Input
                  id="group-name"
                  type="text"
                  placeholder="Enter group name"
                  value={groupName}
                  onChange={(e) => handleGroupNameChange(e.target.value)}
                  className={groupNameError ? "border-destructive" : ""}
                />
                {groupNameError && (
                  <p className="text-sm text-destructive mt-1">
                    {groupNameError}
                  </p>
                )}
              </div>
            </>
          )}
        </div>

        <SheetFooter className="flex-col sm:flex-row gap-2">
          <SheetClose asChild>
            <Button
              type="button"
              variant="outline"
              onClick={handleCancel}
              className="w-full sm:w-auto"
            >
              Cancel
            </Button>
          </SheetClose>
          <Button
            type="button"
            onClick={handleSubmit}
            disabled={!canSubmit}
            className="w-full sm:w-auto bg-green-600 hover:bg-green-700 text-white"
          >
            Start Conversation
          </Button>
        </SheetFooter>
      </SheetContent>
    </Sheet>
  );
};
