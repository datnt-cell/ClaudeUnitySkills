---
name: unity-awaitable
description: "UnityEngine.Awaitable (Unity 2023.1+): frame/time/thread waits, cancellation, await-once pooling, AwaitableCompletionSource, AsTask and UniTask interop, and how it differs from UniTask and Task. Awaitable 的帧/时间/线程等待、取消、只能 await 一次、与 UniTask/Task 的差异。"
type: reference
---

# UnityEngine.Awaitable

Sub-doc of [unitask-design](SKILL.md). The engine's built-in awaitable: no package needed. Source tags used below:

- **[API]** / **[Manual]**: Unity 6000.7 [scripting reference](https://docs.unity.com/en-us/engine/6000.7/script-reference/unityengine/awaitable) / [manual](https://docs.unity.com/en-us/engine/6000.7/manual/scripting/programming-distribute-work-threads/async-await-support). The [2023.2 class page](https://docs.unity3d.com/2023.2/Documentation/ScriptReference/Awaitable.html) lists the same members except `LogExceptionsAndForget`.
- **[observed]**: measured on Unity 6.3; details in `unity-code` → `references/procedures.md` A7, A8, A12.

Check the project's Unity version before using a member: the pages above do not say which release added each overload.

## Pick Awaitable, UniTask or Task

| Need | Use |
|------|-----|
| Unity 6+, one consumer per operation, frame/time/thread waits | `Awaitable` (no dependency) |
| Project already uses UniTask; `WhenAll`/`WhenAny`, PlayerLoop timing choice, triggers, async LINQ, tracker | UniTask |
| Several consumers or repeated awaits, no UniTask | `Task` (`AsTask()` below) |
| Short, parallel, compute-heavy work | Job system, not async [Manual] |

`Awaitable` has no built-in `WhenAll` / `WhenAny` [Manual]. `async` alone never creates a thread.

## API

| Member | Resumes | Notes |
|--------|---------|-------|
| `NextFrameAsync(CancellationToken = default)` | next frame | main thread only, completes on main thread |
| `WaitForSecondsAsync(float seconds, CancellationToken = default)` | after `seconds` | main thread only, completes on main thread |
| `EndOfFrameAsync(CancellationToken = default)` | after all subsystems ran this frame | main thread only; **never completes in Edit mode**; incompatible with batchmode |
| `FixedUpdateAsync(CancellationToken = default)` | next fixed update | main thread only; **completes only in Play mode** |
| `FromAsyncOperation(AsyncOperation op, CancellationToken = default)` | when `op` completes | |
| `MainThreadAsync()` | main thread | immediate if already there |
| `BackgroundThreadAsync()` | ThreadPool thread | immediate if already there; not on Web (no managed threads) |
| `awaitable.IsCompleted` | — | property |
| `awaitable.Cancel()` | — | the awaiter gets `OperationCanceledException` |
| `awaitable.LogExceptionsAndForget()` | — | 6000.7; logs exceptions of a fire-and-forget call; does not cancel or change lifetime |

All static members are on `UnityEngine.Awaitable` [API]. `Awaitable<T>` is the result-returning form. `AsyncOperation`s such as `Resources.LoadAsync` can also be awaited directly [Manual].

## Rules

### 1. Await an instance once

Instances are pooled and returned to the pool once awaited. A second `await` is undefined behavior: exception or deadlock [Manual].

```csharp
var load = LoadAsync();
await load;
await load;            // ❌ the instance may already belong to another operation

public static class AwaitableExtensions {
    public static async Task AsTask(this Awaitable a) { await a; }            // one Task allocation
    public static async Task<T> AsTask<T>(this Awaitable<T> a) { return await a; }
}
var shared = LoadAsync().AsTask();   // ✅ await many times, or pass to Task.WhenAll
```

### 2. Every await has an owner token

`Destroy` and Play-mode exit do not cancel awaits [API, observed]. Pass `destroyCancellationToken` from a `MonoBehaviour`, `Application.exitCancellationToken` from plain C#.

```csharp
async Awaitable Start() {
    var token = destroyCancellationToken;   // cache before the first await
    try {
        while (true) await Awaitable.WaitForSecondsAsync(1f, token);
    }
    catch (OperationCanceledException) { } // destroyed: normal exit
}
```

`Cancel()` and the token are equivalent for methods that take a token [API]. Cancellation **aborts** the wait: code after the `await` does not run. To "finish early and continue", catch the exception around that `await` [API].

### 3. Completion resumes inline

A continuation runs synchronously when completion is triggered, in the same frame [Manual]. So `source.SetResult()` runs the awaiting code before `SetResult` returns: set your own state **before** calling it. `Task` started on the main thread instead waits for the next `Update` [Manual].

### 4. Threads

- Called on the main thread, an `Awaitable` method resumes on the main thread; otherwise on a ThreadPool thread, unless documented otherwise [Manual].
- `MainThreadAsync` / `BackgroundThreadAsync` affect only the current method [Manual].
- Coming back with `MainThreadAsync` waits for the next main-thread frame update [Manual].
- Unity APIs stay on the main thread. Release players skip the check [Manual, observed]: test threading in a development build.
- Background work outlives Play mode: pass `Application.exitCancellationToken` [Manual].

```csharp
string json = JsonUtility.ToJson(data);          // main thread
await Awaitable.BackgroundThreadAsync();
File.WriteAllText(path, json);                   // IO off the main thread
await Awaitable.MainThreadAsync();
```

## AwaitableCompletionSource

Code-driven completion (the `UniTaskCompletionSource` / `TaskCompletionSource` counterpart) [API].

| Member (`AwaitableCompletionSource` and `<T>`) | Behavior |
|--------|----------|
| `Awaitable` | the instance to await |
| `SetResult()` / `SetResult(in T value)` | complete |
| `SetCanceled()`, `SetException(Exception)` | complete as canceled / faulted |
| `TrySetResult`, `TrySetCanceled`, `TrySetException` | same, returning `false` instead of failing when not possible |
| `Reset()` | reuse the source; `Awaitable` becomes a new object |

```csharp
readonly AwaitableCompletionSource<string> _name = new();

public Awaitable<string> WaitForNameAsync() {
    _name.Reset();               // fresh Awaitable per request
    return _name.Awaitable;      // one consumer only (rule 1)
}
public void OnSubmit(string value) => _name.TrySetResult(value);
```

## Interop

- **Awaitable → UniTask** (UniTask 2.5.10, `UnityAwaitableExtensions.cs`, `UNITY_2023_1_OR_NEWER`): `awaitable.AsUniTask()` and `AsUniTask<T>()`. It consumes the instance. The result is a `UniTask`, itself single-await (use `.Preserve()`).
- **UniTask → Awaitable**: no conversion in UniTask 2.5.10. Await the UniTask inside an `async Awaitable` method.
- **Coroutine**: a coroutine can `yield return` an `Awaitable`, not an `Awaitable<T>` [Manual].
- **Tests**: `[UnityTest]` cannot return `Awaitable`; return it as the `IEnumerator` [Manual]:

```csharp
[UnityTest] public IEnumerator Works() {
    async Awaitable Impl() { await Awaitable.NextFrameAsync(); }
    return Impl();
}
```

## Scale

A `while (true) await NextFrameAsync()` loop on every GameObject is likely to cause performance problems: use one central manager [Manual]. The advantage over iterator coroutines also shrinks when many run concurrently [Manual].

## Checklist

- [ ] No instance awaited or `AsUniTask()`ed twice; fan-out goes through `AsTask()`.
- [ ] Long waits take `destroyCancellationToken` or `Application.exitCancellationToken`; `OperationCanceledException` handled.
- [ ] No Unity API between `BackgroundThreadAsync()` and `MainThreadAsync()`.
- [ ] `EndOfFrameAsync` / `FixedUpdateAsync` not used by Editor or batchmode code.
- [ ] Fire-and-forget calls log their exceptions (`try/catch` inside, or `LogExceptionsAndForget()` where available).
