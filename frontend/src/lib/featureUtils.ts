import { toast } from "@/hooks/use-toast";

export const handleFeatureNotSupported = (feature: string) => {
  toast({
    title: "Feature not supported",
    description: `${feature} is not yet supported`,
  });
};
