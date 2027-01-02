using System.Text.Json;
using OpenResearch.ChooseCheckStop;
using OpenResearch.ChooseCheckStop.Lab;

switch (args)
{
    case ["--adapter"]:
        // Only the repository's synthetic vector runner uses this JSON format.
        using (var document = JsonDocument.Parse(Console.In.ReadToEnd()))
        {
            var rows = new List<object?[]>();
            foreach (var item in document.RootElement.EnumerateArray())
            {
                var calls = new List<string>();
                var client = CaseStatusBinding.Bind((frame, _) =>
                {
                    calls.Add(Convert.ToHexStringLower(frame.Span));
                    if (item[1].ValueKind == JsonValueKind.Null)
                        throw new TimeoutException();

                    return Task.FromResult<ReadOnlyMemory<byte>>(Convert.FromHexString(item[1].GetString()!));
                });

                string? reference = item[0].ValueKind == JsonValueKind.String ? item[0].GetString() : null;
                var status = await client.CheckAsync(reference);
                string? value = status switch
                {
                    CaseStatus.Received => "RECEIVED",
                    CaseStatus.InReview => "IN_REVIEW",
                    CaseStatus.Decided => "DECIDED",
                    CaseStatus.Unavailable => null,
                    _ => throw new InvalidOperationException()
                };
                rows.Add([calls, value]);
            }
            Console.Write(JsonSerializer.Serialize(rows));
        }
        break;

    case ["--pipe"]:
        // Isolated test IPC. Each synthetic lookup uses a single request/response pair.
        var bound = CaseStatusBinding.Bind(async (frame, token) =>
        {
            Console.WriteLine(Convert.ToHexStringLower(frame.Span));
            await Console.Out.FlushAsync(token);
            var reply = await Console.In.ReadLineAsync(token);
            return reply is null or "-" ? throw new IOException() : Convert.FromHexString(reply);
        });
        foreach (string reference in new[] { "C-0002", "C-0001", "C-0001" })
            Console.WriteLine(await bound.CheckAsync(reference));
        break;

    case []:
        await Checks.RunAsync();
        break;

    default:
        throw new ArgumentException("Unknown test mode.");
}
