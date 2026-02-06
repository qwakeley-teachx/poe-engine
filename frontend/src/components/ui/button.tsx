import * as React from "react"
import { cn } from "@/lib/utils"

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "default" | "secondary" | "ghost" | "destructive"
  size?: "default" | "sm" | "lg"
}

const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant = "default", size = "default", ...props }, ref) => {
    return (
      <button
        className={cn(
          "inline-flex items-center justify-center rounded-lg text-sm font-semibold transition-all duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-forge-primary/50 disabled:pointer-events-none disabled:opacity-50",
          {
            "bg-gradient-to-r from-forge-primary to-forge-primary-dark text-forge-bg hover:from-forge-primary-light hover:to-forge-primary shadow-forge hover:shadow-forge-glow": variant === "default",
            "bg-forge-surface text-forge-text border border-forge-border hover:bg-forge-card hover:border-forge-border-light": variant === "secondary",
            "hover:bg-forge-border/30 text-forge-text-muted hover:text-forge-text": variant === "ghost",
            "bg-red-900/80 text-white hover:bg-red-800 border border-red-800": variant === "destructive",
          },
          {
            "h-10 px-5 py-2": size === "default",
            "h-8 px-3 text-xs": size === "sm",
            "h-12 px-8 text-base": size === "lg",
          },
          className
        )}
        ref={ref}
        {...props}
      />
    )
  }
)
Button.displayName = "Button"

export { Button }
