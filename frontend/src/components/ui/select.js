import * as React from "react";
import { cn } from "../../lib/utils";
import { ChevronDown } from "lucide-react";

const SelectContext = React.createContext({});

const Select = ({ children, value, onValueChange, defaultValue }) => {
  const [open, setOpen] = React.useState(false);
  const [selected, setSelected] = React.useState(value || defaultValue || "");
  const ref = React.useRef(null);

  React.useEffect(() => {
    if (value !== undefined) setSelected(value);
  }, [value]);

  React.useEffect(() => {
    const handleClickOutside = (e) => {
      if (ref.current && !ref.current.contains(e.target)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const handleSelect = (val) => {
    setSelected(val);
    onValueChange && onValueChange(val);
    setOpen(false);
  };

  return (
    <SelectContext.Provider value={{ open, setOpen, selected, handleSelect }}>
      <div ref={ref} className="relative">
        {children}
      </div>
    </SelectContext.Provider>
  );
};

const SelectTrigger = React.forwardRef(({ className, children, ...props }, ref) => {
  const { open, setOpen } = React.useContext(SelectContext);
  return (
    <button
      ref={ref}
      onClick={() => setOpen(!open)}
      className={cn(
        "flex h-10 w-full items-center justify-between rounded-md border border-white/20 bg-white/5 px-3 py-2 text-sm text-gray-200 focus:outline-none focus:ring-2 focus:ring-[#00ff88]/50 disabled:cursor-not-allowed disabled:opacity-50 transition-colors",
        className
      )}
      {...props}
    >
      {children}
      <ChevronDown className={cn("h-4 w-4 opacity-50 transition-transform", open && "rotate-180")} />
    </button>
  );
});
SelectTrigger.displayName = "SelectTrigger";

const SelectValue = ({ placeholder }) => {
  const { selected } = React.useContext(SelectContext);
  return <span>{selected || placeholder}</span>;
};

const SelectContent = ({ className, children }) => {
  const { open } = React.useContext(SelectContext);
  if (!open) return null;
  return (
    <div
      className={cn(
        "absolute z-50 mt-1 w-full rounded-md border border-white/20 bg-[#1a1a2e] shadow-lg py-1 max-h-60 overflow-auto",
        className
      )}
    >
      {children}
    </div>
  );
};

const SelectItem = ({ className, value, children }) => {
  const { handleSelect, selected } = React.useContext(SelectContext);
  return (
    <div
      onClick={() => handleSelect(value)}
      className={cn(
        "px-3 py-2 text-sm cursor-pointer hover:bg-white/10 text-gray-200 transition-colors",
        selected === value && "bg-[#00ff88]/10 text-[#00ff88]",
        className
      )}
    >
      {children}
    </div>
  );
};

export { Select, SelectTrigger, SelectValue, SelectContent, SelectItem };
