# Unity IAP 5: cross-store gotchas

API names read from the `com.unity.purchasing` 5.4.3 package source unless a source is named. Not run
against a store or device. Newer releases exist (5.6.x): recheck after a bump.

## Subscription status

- `order.Info.PurchasedProductInfo[n].subscriptionInfo` is `null` for non-subscriptions and when
  parsing fails (the exception is swallowed): treat `null` as unknown, not expired.
- `IsSubscribed`, `IsExpired`, `IsCancelled`, `IsAutoRenewing`, `IsFreeTrial`,
  `IsIntroductoryPricePeriod` return `Result` (`True` / `False` / `Unsupported`), not `bool`:
  compare `== Result.True`. `GetPurchaseDate` returns `DateTime`, `GetRemainingTime` `TimeSpan`.
- Apple: `IsSubscribed` = expiration date not yet passed; non-renewing subscriptions give
  `Unsupported`. `IsCancelled` = revocation date passed (refund), not "auto-renew off";
  `IsAutoRenewing` only means not revoked and not expired.
- Google: the client has no expiry. The SDK extrapolates one from purchase time plus billing period
  until it is in the future, so `IsSubscribed` reads `True` for any returned purchase with a known
  period (`False` without one). `IsCancelled` = auto-renew off. Trial and intro flags come from
  `developerPayload`, which current Play purchases lack, so expect `False`. Gate on the purchase
  being returned by the store; take real expiry and trial state from your server.
- Single product: `CheckEntitlement(product)` returns nothing; `OnCheckEntitlement` delivers an
  `Entitlement` with `EntitlementStatus` `Unknown`, `NotEntitled`, `EntitledUntilConsumed`,
  `EntitledButNotFinished` or `FullyEntitled`. `Unknown` = query failed: do not revoke.

## Purchase date

`GetPurchaseDate()` (SDK doc comment): Apple = purchased **or renewed**; Google = **originally**
purchased. Never compute "subscribed since" or an expiry from it across stores. Apple's
`Transaction.purchaseDate` is the charge date (purchase, restore, renewal after a lapse).

## Account changes

- `OnAuthAccountChanged` (IAP 5.4+) fires when the **Unity Authentication** player changes mid-session
  (needs `com.unity.services.authentication` 3.0.0+), not on the first sign-in.
- Product and purchase caches are cleared only if it has a subscriber. In the handler, drop your own
  entitlement cache (`Iap5Store.Entitled` is not cleared and the adapter does not subscribe), then
  `FetchCatalog` (if used), `FetchProducts`, `FetchPurchases`.
- A switch of Apple ID or Google account is a different thing: no callback for it was verified;
  re-fetch purchases on resume [added, unverified].

## Store extensions off-platform

`StoreController.AppleStoreExtendedService`, `AppleStoreExtendedProductService`,
`AppleStoreExtendedPurchaseService`, `GooglePlayStoreExtendedService` and
`GooglePlayStoreExtendedPurchaseService` are `null` on other platforms and in the Editor (upgrade
guide): use `?.`, including before `+=`. `order.Info.Google` is `null` for other stores; null-check
`order.Info.Apple` fields too.

## Apple promoted purchases

```csharp
var apple = store.AppleStoreExtendedPurchaseService;          // null off Apple
if (apple != null) apple.OnPromotionalPurchaseIntercepted += product => gate.Ask(product,
    onAllowed: () => apple.ContinuePromotionalPurchases());   // gate = your parental gate / tutorial check
```

Subscribe before `FetchProducts` (interception is switched on there). Once subscribed, an
intercepted purchase waits until `ContinuePromotionalPurchases()` is called.

## Obfuscated account IDs

|       | Set before buying                                                       | Read from an order                                     |
| ----- | ----------------------------------------------------------------------- | ------------------------------------------------------ |
| Google | `GooglePlayStoreExtendedService?.SetObfuscatedAccountId(string)` (and `SetObfuscatedProfileId`) | `order.Info.Google?.ObfuscatedAccountId` |
| Apple  | `AppleStoreExtendedService?.SetAppAccountToken(Guid)`                  | `order.Info.Apple?.AppAccountToken` (`Guid?`)          |

- Google: at most 64 characters, no cleartext PII (Play blocks the purchase); send a one-way hash or
  encrypted id (`BillingFlowParams.Builder` reference).
- Apple takes a `Guid`, not a hash string: store a per-player GUID on your backend. On the StoreKit 1
  fallback it is sent as the application username.
- Set it after sign-in on every launch and after an account change [added]; orders made without it,
  or outside your purchase call, have none, so keep a server-side fallback.

Sources: docs.unity.com/en-us/iap/upgrade-to-iap-v5,
docs.unity.com/en-us/iap/use-google-play-billing-extensions,
developer.android.com/reference/com/android/billingclient/api/BillingFlowParams.Builder,
developer.apple.com/documentation/storekit/transaction/purchasedate.
