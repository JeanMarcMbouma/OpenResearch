namespace OpenResearch.ChooseCheckStop.Lab;

/// <summary>Platform composition for the draft 0.1 synthetic lab only.</summary>
public static class CaseStatusBinding
{
    /// <summary>Bind a single exchange supplied by the lab host for one verified context.</summary>
    /// <remarks>
    /// The exchange must return promptly with a task for one complete bounded reply.
    /// It must preserve request association and never retry. The SDK cannot authenticate it.
    /// Keep it private to the host and inject only the resulting client into application code.
    /// </remarks>
    public static ICaseStatusClient Bind(
        Func<ReadOnlyMemory<byte>, CancellationToken, Task<ReadOnlyMemory<byte>>> exchange)
    {
        ArgumentNullException.ThrowIfNull(exchange);
        if (exchange.GetInvocationList().Length != 1)
            throw new ArgumentException("Exactly one exchange is required.", nameof(exchange));

        return new BoundClient(exchange);
    }
}
