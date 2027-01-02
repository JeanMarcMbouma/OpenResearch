# Choose, Check and Stop for .NET

**0.1.0-preview.1 · .NET 10 · Synthetic evaluation only**

The C# client implements the application side of draft 0.1, `CASE-STATUS/1`. An agency’s platform supplies a client bound to the current resident and return channel. Application code selects one case reference. Only the authority can decide whether to release a status.

## Application code

Inject `ICaseStatusClient` for the current verified context. Run the check once when the resident asks. Avoid invoking it from a render loop, page refresh, automated notification or retry policy.

```csharp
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
```

A case reference has the exact form `C-0001` with four ASCII digits. Leading zeros matter. Invalid references never reach the exchange. Each valid invocation makes at most one call. The library has no automatic retry, alternate route, logging, analytics or status cache.

**Unavailable means no confirmed status.** Refusal, invalid input, cancellation, timeout, missing replies and unexpected replies look the same. A permission might already be spent. Do not automatically submit another request, infer that a record exists, or assume a cancellation withdrew consent. Use the agency’s established support route. `Decided` reveals no decision details.

## Platform integration

The separate `OpenResearch.ChooseCheckStop.Lab.CaseStatusBinding.Bind` entry point accepts one host-supplied asynchronous exchange. Keep this composition in the lab host. The application receives only the resulting interface. A missing exchange or multicast delegate is a configuration error. Never share a bound instance across resident sessions.

The exchange receives one exact 29-byte request as `ReadOnlyMemory<byte>` plus a cancellation token, and returns a `Task<ReadOnlyMemory<byte>>` containing one complete bounded reply. It must start asynchronously, keep the buffers stable, respect cancellation, avoid retries and never throw from a cancellation callback. The client stops waiting for a pending task after five seconds or earlier cancellation. This local wait limit cannot interrupt a synchronously blocked provider or reverse an operation. A host must separately bound reads and work.

Only the three exact ASCII success frames ending in LF can produce a status. The client does not trim, coerce, translate or negotiate. It cannot verify an exchange supplied by a dishonest host. An exact but fabricated success would be accepted. There is no production transport or public network endpoint in this package.

Do not put identities, policy, grants, endpoints, credentials or selectable fields in application inputs. Keep authorisation, replay protection, auditing and recovery at the resource. Treat returned statuses as restricted. Never log the reference, request or result.

## Build and verify

From the repository’s `sdk/dotnet` directory with .NET 10 SDK, Python 3 with SQLite, and Node.js available, run

```sh
python3 -B verify.py
```

This creates a local preview package under `artifacts/`, builds a clean consumer and runs the C# checks, shared lab vectors and synthetic authority round trips. No external package feed or account is required. For development, `dotnet build ChooseCheckStop.slnx -c Release -m:1` builds the source and `dotnet run --project tests -c Release --no-build` runs just the C# checks. The compiled example is in `samples/ResidentView.cs`.

This is a client experiment. No approval to handle real data, publish a package or deploy a service follows from these tests. See the [specification](https://github.com/JeanMarcMbouma/OpenResearch/blob/main/specification/specification.md) and [open questions](https://github.com/JeanMarcMbouma/OpenResearch/blob/main/specification/unknowns.md).
