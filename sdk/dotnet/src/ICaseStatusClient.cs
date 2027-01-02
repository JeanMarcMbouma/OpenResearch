namespace OpenResearch.ChooseCheckStop;

/// <summary>The complete set of application results for CASE-STATUS/1.</summary>
public enum CaseStatus
{
    /// <summary>No confirmed status. The permission may already have been used.</summary>
    Unavailable = 0,

    /// <summary>The agency received the case.</summary>
    Received = 1,

    /// <summary>The case is under review.</summary>
    InReview = 2,

    /// <summary>A decision exists. Its contents remain private.</summary>
    Decided = 3
}

/// <summary>A single platform-bound operation. Scope each instance to one verified context.</summary>
public interface ICaseStatusClient
{
    /// <summary>Check one case. A successful disclosure can consume a one-use grant.</summary>
    /// <param name="reference">Uppercase C, a hyphen and four ASCII digits, including leading zeros.</param>
    /// <param name="cancellationToken">Stops waiting. Does not withdraw or reverse a use.</param>
    /// <returns>A confirmed status or <see cref="CaseStatus.Unavailable"/>. Never retry automatically.</returns>
    Task<CaseStatus> CheckAsync(string? reference, CancellationToken cancellationToken = default);
}
