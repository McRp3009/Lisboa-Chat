import { useState } from "react";
import { toast } from "sonner";
import { chatService, type Conversation } from "@/services/chatService";
import { useAuth } from "@/contexts/AuthContext";

export const useNewChat = () => {
  const [emails, setEmails] = useState<string[]>([""]);
  const [emailErrors, setEmailErrors] = useState<string[]>([]);
  const [groupName, setGroupName] = useState<string>("");
  const [groupNameError, setGroupNameError] = useState<string>("");
  const { user } = useAuth();

  const validateEmail = (email: string): boolean => {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(email);
  };

  const handleEmailChange = (index: number, value: string) => {
    const newEmails = [...emails];
    newEmails[index] = value;
    setEmails(newEmails);

    const newErrors = [...emailErrors];
    if (value && !validateEmail(value)) {
      newErrors[index] = "Please enter a valid email address";
    } else {
      newErrors[index] = "";
    }
    setEmailErrors(newErrors);
  };

  const addEmailField = () => {
    setEmails([...emails, ""]);
    setEmailErrors([...emailErrors, ""]);
  };

  const removeEmailField = (index: number) => {
    if (emails.length > 1) {
      const newEmails = emails.filter((_, i) => i !== index);
      const newErrors = emailErrors.filter((_, i) => i !== index);
      setEmails(newEmails);
      setEmailErrors(newErrors);
    }
  };

  const handleGroupNameChange = (value: string) => {
    setGroupName(value);
    if (value.trim() === "") {
      setGroupNameError("Group name is required for group conversations");
    } else if (value.trim().length < 2) {
      setGroupNameError("Group name must be at least 2 characters long");
    } else {
      setGroupNameError("");
    }
  };

  const resetForm = () => {
    setEmails([""]);
    setEmailErrors([]);
    setGroupName("");
    setGroupNameError("");
  };

  const validEmails = emails.filter(email => email.trim() !== "");
  const isGroupConversation = validEmails.length > 1;

  const canSubmit = emails.some(email => email.trim() !== "") &&
    !emailErrors.some(error => error !== "") &&
    (!isGroupConversation || (groupName.trim() !== "" && groupNameError === ""));

  const submitNewChat = async (): Promise<Conversation | null> => {
    // Filter out empty emails and validate     

    console.log("Submitting new chat with emails:", emails);

    const validEmails = emails.filter(email => email.trim() !== "");

    if (validEmails.length === 0) {
      toast.error("Please enter at least one email address");
      return null;
    }

    // Check for validation errors
    const hasErrors = validEmails.some((email) => {
      const originalIndex = emails.findIndex(e => e === email);
      return emailErrors[originalIndex] !== "";
    });

    if (hasErrors) {
      toast.error("Please fix email validation errors before continuing");
      return null;
    }

    // Check group name validation for group conversations
    if (isGroupConversation && (groupName.trim() === "" || groupNameError !== "")) {
      toast.error("Please enter a valid group name");
      return null;
    }

    try {

      const allEmails = user
        ? Array.from(new Set([user.email, ...validEmails]))
        : validEmails;

      const result = await chatService.createConversation(allEmails, isGroupConversation ? groupName : undefined);

      console.log("Conversation created:", result);

      // Check if this is an existing DM conversation
      if (result.type === "dm" && result.is_new === false) {
        toast.info("DM conversation already existing");
      } else {
        toast.success(`Starting conversation with ${allEmails.length} participant${allEmails.length > 2 ? 's' : ''}: ${allEmails.join(", ")}`);
      }

      resetForm();
      return result;
    } catch {
      toast.error("Failed to create conversation. Please try again.");
      return null;
    }
  };

  return {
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
  };
};
