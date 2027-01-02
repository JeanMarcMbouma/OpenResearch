using System.Globalization;
using System.Text;
using OpenResearch.ChooseCheckStop;
using OpenResearch.ChooseCheckStop.Lab;

internal static class Checks
{
    private static void Require(bool pass, string check)
    {
        if (!pass) throw new InvalidOperationException(check);
    }

    private static Task<ReadOnlyMemory<byte>> Reply(byte[] value) =>
        Task.FromResult<ReadOnlyMemory<byte>>(value);

    public static async Task RunAsync()
    {
        await ReferencesAsync();
        await RepliesAsync();
        await FaultsAsync();
        await ConcurrentAsync();
        await DeadlineAsync();

        // Deliberate negative control. A substituted host can lie using a valid frame.
        var fabricated = CaseStatusBinding.Bind((_, _) => Reply("STATUS DECIDED\n"u8.ToArray()));
        Require(await fabricated.CheckAsync("C-9999") == CaseStatus.Decided, "Unexpected trust model.");
        Console.WriteLine("LIMIT a substituted C# exchange can fabricate a well-formed status");
    }

    private static async Task ReferencesAsync()
    {
        int calls = 0;
        string expected = "";
        bool matched = true;
        var client = CaseStatusBinding.Bind((request, _) =>
        {
            calls++;
            matched &= request.Span.SequenceEqual(Encoding.ASCII.GetBytes(expected));
            return Reply("STATUS IN_REVIEW\n"u8.ToArray());
        });
        for (int i = 0; i < 10_000; i++)
        {
            var reference = "C-" + i.ToString("D4", CultureInfo.InvariantCulture);
            expected = $"CCS/0.1 CASE-STATUS/1 {reference}\n";
            Require(await client.CheckAsync(reference) == CaseStatus.InReview && calls == i + 1 && matched,
                "The valid request did not produce exactly one correct frame and result.");
        }

        // Replace each code unit of a valid input with every value outside its grammar.
        int invalid = 0;
        for (int position = 0; position < 6; position++)
        {
            var chars = "C-0001".ToCharArray();
            for (int code = 0; code <= char.MaxValue; code++)
            {
                if (position < 2 ? code == "C-"[position] : code is >= '0' and <= '9') continue;
                chars[position] = (char)code;
                invalid++;
                Require(await client.CheckAsync(new string(chars)) == CaseStatus.Unavailable, "Invalid selector accepted.");
            }
        }
        Require(calls == 10_000, "An invalid selector reached the exchange.");
        Console.WriteLine($"PASS 10000 exact request frames | {invalid} invalid UTF-16 substitutions sent nothing");
    }

    private static async Task RepliesAsync()
    {
        byte[] payload = [];
        int calls = 0, attempts = 0;
        var client = CaseStatusBinding.Bind((_, _) => { calls++; return Reply(payload); });

        async Task ExpectAsync(CaseStatus expected)
        {
            attempts++;
            Require(await client.CheckAsync("C-0001") == expected && calls == attempts, "Reply mismatch or retry.");
        }

        int mutations = 0;
        foreach (var (token, status) in new[]
        {
            ("RECEIVED", CaseStatus.Received), ("IN_REVIEW", CaseStatus.InReview), ("DECIDED", CaseStatus.Decided)
        })
        {
            payload = Encoding.ASCII.GetBytes($"STATUS {token}\n");
            await ExpectAsync(status);
            for (int i = 0; i < payload.Length; i++)
            {
                var original = payload[i];
                for (int candidate = 0; candidate <= byte.MaxValue; candidate++)
                {
                    if (candidate == original) continue;
                    payload[i] = (byte)candidate;
                    await ExpectAsync(CaseStatus.Unavailable);
                    mutations++;
                }
                payload[i] = original;
            }
            payload = [.. payload, 0];
            await ExpectAsync(CaseStatus.Unavailable);
        }

        payload = new byte[1_000_000];
        "STATUS RECEIVED\n"u8.CopyTo(payload);
        await ExpectAsync(CaseStatus.Unavailable);
        Console.WriteLine($"PASS {mutations} one-byte reply mutations, trailing NULs and oversized reply refused");
    }

    private static async Task FaultsAsync()
    {
        Require(default(CaseStatus) == CaseStatus.Unavailable, "Unsafe default.");
        int calls = 0;
        Func<ReadOnlyMemory<byte>, CancellationToken, Task<ReadOnlyMemory<byte>>> fail =
            (_, _) => { calls++; throw new IOException("synthetic private detail"); };
        bool refused = false;
        try { CaseStatusBinding.Bind(fail + fail); }
        catch (ArgumentException) { refused = true; }
        Require(refused && calls == 0, "Multicast binding accepted.");

        var client = CaseStatusBinding.Bind(fail);
        Require(await client.CheckAsync("C-0001", new CancellationToken(true)) == CaseStatus.Unavailable && calls == 0,
            "Cancelled input sent.");
        var view = new ResidentView(client);
        Require(await view.CheckOnceAsync("C-0001", default) ==
            "Status unavailable. Contact the agency through its usual service." && calls == 1, "Unsafe fallback.");
        var fault = CaseStatusBinding.Bind((_, _) =>
            Task.FromException<ReadOnlyMemory<byte>>(new InvalidOperationException("private")));
        Require(await fault.CheckAsync("C-0001") == CaseStatus.Unavailable, "Fault escaped.");
        Require(await CaseStatusBinding.Bind((_, _) => null!).CheckAsync("C-0001") == CaseStatus.Unavailable,
            "Null task accepted.");

        using var stop = new CancellationTokenSource();
        var late = NewReply();
        CancellationToken observed = default;
        var slow = CaseStatusBinding.Bind((_, token) => { observed = token; calls++; return late.Task; });
        var pending = slow.CheckAsync("C-0001", stop.Token);
        stop.Cancel();
        Require(await pending.WaitAsync(TimeSpan.FromSeconds(2)) == CaseStatus.Unavailable && observed.IsCancellationRequested,
            "Cancellation was ignored.");
        late.SetResult("STATUS RECEIVED\n"u8.ToArray());
        Require(await pending == CaseStatus.Unavailable && calls == 2, "Late reply or retry.");
        Console.WriteLine("PASS safe default, multicast refusal, faults, cancellation before and during use, late result ignored");
    }

    private static TaskCompletionSource<ReadOnlyMemory<byte>> NewReply() =>
        new(TaskCreationOptions.RunContinuationsAsynchronously);

    private static async Task ConcurrentAsync()
    {
        var first = NewReply();
        var second = NewReply();
        int calls = 0;
        var client = CaseStatusBinding.Bind((_, _) => ++calls == 1 ? first.Task : second.Task);
        var a = client.CheckAsync("C-0001");
        var b = client.CheckAsync("C-0002");
        second.SetResult("STATUS DECIDED\n"u8.ToArray());
        Require(await b == CaseStatus.Decided && !a.IsCompleted, "Crossed replies.");
        first.SetResult("UNAVAILABLE\n"u8.ToArray());
        Require(await a == CaseStatus.Unavailable && calls == 2, "Unexpected cached status.");
        Console.WriteLine("PASS overlapping calls completed in reverse order without sharing results");
    }

    private static async Task DeadlineAsync()
    {
        var late = NewReply();
        int calls = 0;
        CancellationToken token = default;
        var client = CaseStatusBinding.Bind((_, t) => { calls++; token = t; return late.Task; });
        var outcome = await client.CheckAsync("C-0001").WaitAsync(TimeSpan.FromSeconds(12));
        Require(outcome == CaseStatus.Unavailable && token.IsCancellationRequested && calls == 1, "Deadline missed.");
        late.SetException(new IOException("synthetic late fault"));
        Console.WriteLine("PASS unanswered asynchronous exchange timed out without a second call");
    }
}
