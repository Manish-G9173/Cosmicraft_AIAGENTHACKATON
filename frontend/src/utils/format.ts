export function formatComponentName(name: string): string {
  return name
    .split("_")
    .map((segment) => {
      if (segment.toLowerCase() === "api") return "API";
      if (segment.toLowerCase() === "ai") return "AI";
      return segment.charAt(0).toUpperCase() + segment.slice(1);
    })
    .join(" ");
}

export function formatTimestamp(isoString: string): string {
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) {
    return isoString;
  }
  return date.toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "medium",
  });
}
