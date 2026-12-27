interface Props {
  error?: string | null;
  message?: string | null;
}

/** The result of the last action, announced to screen readers. */
export function Notice({ error, message }: Props) {
  if (error)
    return (
      <p className="notice notice-error" role="alert">
        {error}
      </p>
    );
  if (message)
    return (
      <p className="notice notice-success" role="status">
        {message}
      </p>
    );
  return null;
}
