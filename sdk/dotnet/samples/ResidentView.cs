using OpenResearch.ChooseCheckStop;

public sealed class ResidentView(ICaseStatusClient cases)
{
    // Invoke only after the resident explicitly asks to check this case.
    public async Task<string> CheckOnceAsync(string? reference, CancellationToken cancellationToken)
    {
        return await cases.CheckAsync(reference, cancellationToken) switch
        {
            CaseStatus.Received => "Received",
            CaseStatus.InReview => "In review",
            CaseStatus.Decided => "Decision made",
            _ => "Status unavailable. Contact the agency through its usual service."
        };
    }
}
