import * as React from "react";
import { cn } from "../../lib/utils";

const Slider = React.forwardRef(
  ({ className, min = 0, max = 100, step = 1, value, onValueChange, defaultValue, ...props }, ref) => {
    const [internalValue, setInternalValue] = React.useState(
      value?.[0] ?? defaultValue?.[0] ?? min
    );

    React.useEffect(() => {
      if (value !== undefined && value[0] !== undefined) {
        setInternalValue(value[0]);
      }
    }, [value]);

    const handleChange = (e) => {
      const newVal = Number(e.target.value);
      setInternalValue(newVal);
      onValueChange && onValueChange([newVal]);
    };

    const percentage = ((internalValue - min) / (max - min)) * 100;

    return (
      <div ref={ref} className={cn("relative flex items-center w-full h-5", className)}>
        <div className="relative w-full h-2 bg-white/20 rounded-full overflow-hidden">
          <div
            className="absolute left-0 top-0 h-full bg-[#00ff88] rounded-full"
            style={{ width: `${percentage}%` }}
          />
        </div>
        <input
          type="range"
          min={min}
          max={max}
          step={step}
          value={internalValue}
          onChange={handleChange}
          className="absolute inset-0 w-full opacity-0 cursor-pointer h-full"
          {...props}
        />
        <div
          className="absolute w-4 h-4 rounded-full bg-white shadow border-2 border-[#00ff88] -translate-y-0 pointer-events-none"
          style={{ left: `calc(${percentage}% - 8px)` }}
        />
      </div>
    );
  }
);

Slider.displayName = "Slider";

export { Slider };
