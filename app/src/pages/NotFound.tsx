import { Link } from "react-router-dom";
import { Button } from "@/components/ui/button";

export default function NotFound() {
  return (
    <div className="flex h-[70vh] flex-col items-center justify-center gap-4 text-center">
      <div className="text-6xl font-semibold tracking-tight">404</div>
      <p className="text-muted-foreground">This memory file doesn't exist.</p>
      <Button asChild><Link to="/memory">Back to Company Memory</Link></Button>
    </div>
  );
}
