import * as React from "react";
import { cn } from "../../lib/utils";

const TabsContext = React.createContext({});

const Tabs = ({ children, defaultValue, value, onValueChange, className }) => {
  const [activeTab, setActiveTab] = React.useState(value || defaultValue || "");

  React.useEffect(() => {
    if (value !== undefined) setActiveTab(value);
  }, [value]);

  const handleChange = (val) => {
    setActiveTab(val);
    onValueChange && onValueChange(val);
  };

  return (
    <TabsContext.Provider value={{ activeTab, handleChange }}>
      <div className={cn("", className)}>{children}</div>
    </TabsContext.Provider>
  );
};

const TabsList = ({ className, children }) => (
  <div
    className={cn(
      "inline-flex h-10 items-center justify-center rounded-md bg-white/10 p-1 text-gray-400",
      className
    )}
  >
    {children}
  </div>
);

const TabsTrigger = ({ className, value, children }) => {
  const { activeTab, handleChange } = React.useContext(TabsContext);
  const isActive = activeTab === value;
  return (
    <button
      onClick={() => handleChange(value)}
      className={cn(
        "inline-flex items-center justify-center whitespace-nowrap rounded-sm px-3 py-1.5 text-sm font-medium transition-all focus-visible:outline-none disabled:pointer-events-none disabled:opacity-50",
        isActive
          ? "bg-[#00ff88] text-black shadow-sm"
          : "hover:bg-white/10 hover:text-gray-200",
        className
      )}
    >
      {children}
    </button>
  );
};

const TabsContent = ({ className, value, children }) => {
  const { activeTab } = React.useContext(TabsContext);
  if (activeTab !== value) return null;
  return (
    <div
      className={cn("mt-2 focus-visible:outline-none", className)}
    >
      {children}
    </div>
  );
};

export { Tabs, TabsList, TabsTrigger, TabsContent };
