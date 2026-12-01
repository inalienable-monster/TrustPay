import type { InputHTMLAttributes } from "react";

interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  helperText?: string;
  error?: string;
}

export function Input({
  label,
  helperText,
  error,
  id,
  className = "",
  ...props
}: InputProps) {
  const inputId = id || props.name;

  return (
    <div className="flex flex-col gap-1.5">
      {label && (
        <label
          htmlFor={inputId}
          className="text-xs font-semibold uppercase tracking-wide text-textSecondary"
        >
          {label}
        </label>
      )}
      <input
        id={inputId}
        className={`tp-input ${error ? "border-statusHigh" : ""} ${className}`}
        {...props}
      />
      {error ? (
        <p className="text-xs text-statusHigh">{error}</p>
      ) : helperText ? (
        <p className="text-xs text-textSecondary">{helperText}</p>
      ) : null}
    </div>
  );
}
