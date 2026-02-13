interface Props {
  message: string;
  onDismiss?: () => void;
}

export function ErrorDisplay({ message, onDismiss }: Props) {
  return (
    <div className="error-display">
      <div className="error-content">{message}</div>
      {onDismiss && (
        <button className="error-dismiss" onClick={onDismiss}>
          Dismiss
        </button>
      )}
    </div>
  );
}
