import * as React from "react";
import { cn } from "../../lib/utils";

const buttonVariants = {
  default: "bg-[#00ff88] text-black hover:bg-[#00cc6e] font-semibold",
  destructive: "bg-red-500 text-white hover:bg-red-600",
  outline: "border border-[#00ff88] text-[#00ff88] hover:bg-[#00ff88]/10",
  ghost: "hover:bg-white/10 text-gray-300",
  link: "text-[#00ff88] underline-offset-4 hover:underline",
};

const sizeVariants = {
  default: "px-4 py-2 text-sm",
  sm: "px-3 py-1.5 text-xs",
  lg: "px-6 py-3 text-base",
  icon: "h-10 w-10 p-0",
};

const Button = React.forwardRef(
  ({ className, variant = "default", size = "default", disabled, children, ...props }, ref) => {
    return (
      <button
        ref={ref}
        className={cn(
          "inline-flex items-center justify-center gap-2 rounded-md font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#00ff88] disabled:pointer-events-none disabled:opacity-50 cursor-pointer",
          buttonVariants[variant] || buttonVariants.default,
          sizeVariants[size] || sizeVariants.default,
          className
        )}
        disabled={disabled}
        {...props}
      >
        {children}
      </button>
    );
  }
);

Button.displayName = "Button";

export { Button };
