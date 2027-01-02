using System.Diagnostics;
using System.Text;

namespace OpenResearch.ChooseCheckStop;

internal sealed class BoundClient(
    Func<ReadOnlyMemory<byte>, CancellationToken, Task<ReadOnlyMemory<byte>>> exchange)
    : ICaseStatusClient
{
    private static readonly TimeSpan WaitLimit = TimeSpan.FromSeconds(5);

    public async Task<CaseStatus> CheckAsync(string? reference, CancellationToken cancellationToken = default)
    {
        if (cancellationToken.IsCancellationRequested ||
            reference is not { Length: 6 } ||
            !reference.StartsWith("C-", StringComparison.Ordinal) ||
            reference.AsSpan(2).ContainsAnyExceptInRange('0', '9'))
            return CaseStatus.Unavailable;

        var request = Encode(reference);
        var start = Stopwatch.GetTimestamp();
        using var wait = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
        wait.CancelAfter(WaitLimit);

        Task<ReadOnlyMemory<byte>>? pending = null;
        try
        {
            wait.Token.ThrowIfCancellationRequested();
            pending = exchange(request, wait.Token);
            if (pending is null)
                return CaseStatus.Unavailable;

            var reply = await pending.WaitAsync(wait.Token).ConfigureAwait(false);
            if (wait.IsCancellationRequested || Stopwatch.GetElapsedTime(start) >= WaitLimit)
                return CaseStatus.Unavailable;

            return Decode(reply.Span);
        }
        catch (Exception error) when (error is not OutOfMemoryException)
        {
            // A transport error can contain private data. Never surface or log it.
            // Observe late faults even if the exchange ignored cancellation.
            if (pending is not null && wait.IsCancellationRequested)
                _ = pending.ContinueWith(static t => { _ = t.Exception; },
                    CancellationToken.None, TaskContinuationOptions.OnlyOnFaulted |
                    TaskContinuationOptions.ExecuteSynchronously, TaskScheduler.Default);

            return CaseStatus.Unavailable;
        }
    }

    private static byte[] Encode(string reference)
    {
        // Validation has already restricted the selector to six ASCII characters.
        var prefix = "CCS/0.1 CASE-STATUS/1 "u8;
        var frame = new byte[prefix.Length + reference.Length + 1];
        prefix.CopyTo(frame);
        Encoding.ASCII.GetBytes(reference.AsSpan(), frame.AsSpan(prefix.Length));
        frame[^1] = (byte)'\n';
        return frame;
    }

    private static CaseStatus Decode(ReadOnlySpan<byte> reply)
    {
        if (reply.SequenceEqual("STATUS RECEIVED\n"u8)) return CaseStatus.Received;
        if (reply.SequenceEqual("STATUS IN_REVIEW\n"u8)) return CaseStatus.InReview;
        if (reply.SequenceEqual("STATUS DECIDED\n"u8)) return CaseStatus.Decided;
        return CaseStatus.Unavailable;
    }
}
