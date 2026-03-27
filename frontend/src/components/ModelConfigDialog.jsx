import React, { useState, useEffect } from "react";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Settings, CheckCircle2, XCircle, Loader2 } from "lucide-react";
import { motion } from "framer-motion";
import { toast } from "sonner";
import api from "@/lib/api";

export function ModelConfigDialog({ hasApiKey, onConfigUpdate }) {
    const [open, setOpen] = useState(false);
    const [tempApiKey, setTempApiKey] = useState("");
    const [tempProvider, setTempProvider] = useState("gemini");
    const [tempModelName, setTempModelName] = useState("gemini-2.5-pro");
    const [status, setStatus] = useState("idle");
    const [showConfig, setShowConfig] = useState(!hasApiKey);

    useEffect(() => {
        if (open && !hasApiKey) {
            setShowConfig(true);
        }
    }, [open, hasApiKey]);

    const handleSave = async () => {
        if (!tempApiKey) {
            toast.error("Please enter your API key");
            return;
        }

        setStatus("testing");

        try {
            await api.updateConfig(tempApiKey, tempProvider, tempModelName);
            
            setStatus("success");
            toast.success("API key saved successfully!");
            setTempApiKey("");
            
            if (onConfigUpdate) {
                onConfigUpdate();
            }
            
            setTimeout(() => {
                setOpen(false);
                setShowConfig(false);
            }, 1000);
        } catch (err) {
            setStatus("error");
            toast.error("Failed to save configuration");
        }
    };

    const StatusIndicator = () => {
        if (!hasApiKey && status === "idle") {
            return (
                <div className="flex items-center gap-2 text-amber-600">
                    <XCircle className="w-4 h-4" />
                    <span className="text-sm font-medium">Not Configured</span>
                </div>
            );
        }

        if (status === "idle" && hasApiKey) {
            return (
                <div className="flex items-center gap-2 text-green-600">
                    <CheckCircle2 className="w-4 h-4" />
                    <span className="text-sm font-medium">Configured</span>
                </div>
            );
        }

        if (status === "testing") {
            return (
                <div className="flex items-center gap-2 text-yellow-600">
                    <motion.div
                        animate={{ rotate: 360 }}
                        transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
                    >
                        <Loader2 className="w-4 h-4" />
                    </motion.div>
                    <span className="text-sm font-medium">Saving...</span>
                </div>
            );
        }

        if (status === "success") {
            return (
                <motion.div
                    initial={{ scale: 0 }}
                    animate={{ scale: 1 }}
                    className="flex items-center gap-2 text-green-600"
                >
                    <CheckCircle2 className="w-4 h-4" />
                    <span className="text-sm font-medium">Saved!</span>
                </motion.div>
            );
        }

        if (status === "error") {
            return (
                <motion.div
                    initial={{ scale: 0 }}
                    animate={{ scale: 1 }}
                    className="flex items-center gap-2 text-red-600"
                >
                    <XCircle className="w-4 h-4" />
                    <span className="text-sm">Save failed</span>
                </motion.div>
            );
        }
    };

    return (
        <Dialog open={open} onOpenChange={setOpen}>
            <DialogTrigger asChild>
                <Button variant={hasApiKey ? "ghost" : "outline"} size="sm" className="h-9 gap-2">
                    <Settings className="w-4 h-4" />
                    <StatusIndicator />
                </Button>
            </DialogTrigger>
            <DialogContent className="sm:max-w-[500px]">
                <DialogHeader>
                    <DialogTitle className="flex items-center gap-2">
                        <Settings className="w-5 h-5" />
                        LLM Configuration
                    </DialogTitle>
                    <DialogDescription>
                        Configure your AI model settings. Your API key is encrypted and stored securely.
                    </DialogDescription>
                </DialogHeader>

                {(showConfig || !hasApiKey) ? (
                    <div className="space-y-6 py-4">
                        <div className="space-y-2">
                            <Label htmlFor="provider" className="text-sm font-medium">
                                Provider
                            </Label>
                            <select
                                id="provider"
                                value={tempProvider}
                                onChange={(e) => setTempProvider(e.target.value)}
                                className="w-full h-10 px-3 rounded-md border bg-gray-50 dark:bg-gray-900"
                            >
                                <option value="gemini">Google Gemini</option>
                                <option value="openai">OpenAI</option>
                            </select>
                        </div>

                        <div className="space-y-2">
                            <Label htmlFor="model-name" className="text-sm font-medium">
                                Model Name
                            </Label>
                            <Input
                                id="model-name"
                                placeholder="e.g., gemini-2.5-pro"
                                value={tempModelName}
                                onChange={(e) => setTempModelName(e.target.value)}
                                className="bg-gray-50 dark:bg-gray-900"
                            />
                            <p className="text-xs text-muted-foreground">
                                Gemini: gemini-2.5-pro, gemini-1.5-flash | OpenAI: gpt-4o, gpt-4-turbo
                            </p>
                        </div>

                        <div className="space-y-2">
                            <Label htmlFor="api-key" className="text-sm font-medium">
                                API Key
                            </Label>
                            <Input
                                id="api-key"
                                type="password"
                                placeholder="Enter your API key"
                                value={tempApiKey}
                                onChange={(e) => setTempApiKey(e.target.value)}
                                className="bg-gray-50 dark:bg-gray-900"
                            />
                            <p className="text-xs text-muted-foreground">
                                Your API key is encrypted and stored securely in your user account.
                            </p>
                        </div>

                        {status !== "idle" && <StatusIndicator />}
                    </div>
                ) : (
                    <div className="py-8 flex flex-col items-center justify-center gap-4">
                        <StatusIndicator />
                        <Button
                            variant="outline"
                            size="sm"
                            onClick={() => setShowConfig(true)}
                        >
                            Update Configuration
                        </Button>
                    </div>
                )}

                {(showConfig || !hasApiKey) && (
                    <DialogFooter>
                        <Button variant="outline" onClick={() => setOpen(false)}>
                            Cancel
                        </Button>
                        <Button onClick={handleSave} disabled={status === "testing"}>
                            {status === "testing" ? (
                                <>
                                    <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                                    Saving...
                                </>
                            ) : (
                                "Save"
                            )}
                        </Button>
                    </DialogFooter>
                )}
            </DialogContent>
        </Dialog>
    );
}
