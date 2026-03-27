import React, { useState } from 'react';
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { FileText, Loader2 } from "lucide-react";
import { useAuth } from '@/contexts/AuthContext';
import { motion } from 'framer-motion';

export function LoginPage() {
    const { loginWithMicrosoft, loginWithGoogle, loading } = useAuth();
    const [isLoggingIn, setIsLoggingIn] = useState(false);

    const handleMicrosoftLogin = async () => {
        setIsLoggingIn(true);
        try {
            await loginWithMicrosoft();
        } catch (error) {
            setIsLoggingIn(false);
            console.error('Login failed:', error);
        }
    };

    const handleGoogleLogin = async () => {
        setIsLoggingIn(true);
        try {
            await loginWithGoogle();
        } catch (error) {
            setIsLoggingIn(false);
            console.error('Login failed:', error);
        }
    };

    if (loading) {
        return (
            <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 via-white to-violet-50 dark:from-gray-950 dark:via-gray-900 dark:to-gray-950">
                <Loader2 className="w-8 h-8 animate-spin text-primary" />
            </div>
        );
    }

    return (
        <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 via-white to-violet-50 dark:from-gray-950 dark:via-gray-900 dark:to-gray-950 p-4">
            <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5 }}
            >
                <Card className="w-[420px] shadow-2xl border-0">
                    <CardHeader className="text-center space-y-4 pb-6">
                        <div className="mx-auto w-16 h-16 rounded-2xl bg-gradient-to-br from-blue-600 to-violet-600 flex items-center justify-center shadow-lg shadow-blue-500/30">
                            <FileText className="w-8 h-8 text-white" />
                        </div>
                        <div>
                            <CardTitle className="text-2xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-blue-600 to-violet-600">
                                Welcome to Adaptive CV
                            </CardTitle>
                            <CardDescription className="text-base mt-2">
                                AI-Powered Resume Builder
                            </CardDescription>
                        </div>
                    </CardHeader>
                    
                    <CardContent className="space-y-4 px-6 pb-6">
                        <div className="space-y-3">
                            <Button
                                onClick={handleMicrosoftLogin}
                                disabled={isLoggingIn}
                                className="w-full h-11 bg-[#2F2F2F] hover:bg-[#1F1F1F] text-white flex items-center justify-center gap-3 transition-all"
                                size="lg"
                            >
                                {isLoggingIn ? (
                                    <Loader2 className="w-5 h-5 animate-spin" />
                                ) : (
                                    <>
                                        <svg className="w-5 h-5" viewBox="0 0 21 21" fill="none">
                                            <rect x="1" y="1" width="9" height="9" fill="#F25022"/>
                                            <rect x="11" y="1" width="9" height="9" fill="#7FBA00"/>
                                            <rect x="1" y="11" width="9" height="9" fill="#00A4EF"/>
                                            <rect x="11" y="11" width="9" height="9" fill="#FFB900"/>
                                        </svg>
                                        <span>Continue with Microsoft</span>
                                    </>
                                )}
                            </Button>

                            <Button
                                onClick={handleGoogleLogin}
                                disabled={isLoggingIn}
                                variant="outline"
                                className="w-full h-11 border-2 flex items-center justify-center gap-3 hover:bg-gray-50 dark:hover:bg-gray-800 transition-all"
                                size="lg"
                            >
                                {isLoggingIn ? (
                                    <Loader2 className="w-5 h-5 animate-spin" />
                                ) : (
                                    <>
                                        <svg className="w-5 h-5" viewBox="0 0 24 24">
                                            <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
                                            <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
                                            <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"/>
                                            <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/>
                                        </svg>
                                        <span>Continue with Google</span>
                                    </>
                                )}
                            </Button>
                        </div>

                        <div className="text-center pt-4">
                            <p className="text-xs text-muted-foreground">
                                By continuing, you agree to our Terms of Service and Privacy Policy.
                            </p>
                        </div>
                    </CardContent>
                </Card>

                <p className="text-center mt-6 text-sm text-muted-foreground">
                    Parse • Edit • Optimize • Generate Professional PDFs
                </p>
            </motion.div>
        </div>
    );
}
