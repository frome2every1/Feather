#!/usr/bin/env python3
"""Apply the App Store sign-in fix for Apple error -20970 to Feather.

Run from anywhere; paths are relative to the repository root. The fix is
described in FIX-20970.md. Running the script twice is safe.
"""

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def edit(rel, old, new):
    path = ROOT / rel
    text = path.read_text(encoding="utf-8")
    if new in text:
        return
    if old not in text:
        sys.exit("anchor not found in %s: %r" % (rel, old[:80]))
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print("patched", rel)


# 1. AppleIDSignInController.swift
f = "Feather/Backend/AppStore/AppleIDSignInController.swift"

edit(
    f,
    '\t/// GrandSlam answers 403 unless this looks like akd\n'
    '\tprivate static let _userAgent = "akd/1.0 CFNetwork/978.0.7 Darwin/18.7.0"\n',
    '\t/// GrandSlam answers 403 unless this looks like akd\n'
    '\tprivate static let _userAgent = "akd/1.0 CFNetwork/978.0.7 Darwin/18.7.0"\n'
    '\n'
    '\t/// Apple turns down most new anisette identities before it looks at the\n'
    '\t/// account, with error -29004, and never takes a refused one again. A sign-in\n'
    '\t/// tries up to this many fresh identities on the server.\n'
    '\tprivate static let _maxAnisetteIdentities = 20\n',
)

edit(
    f,
    '\t\tlet anisetteHeaders = try await AnisetteRemoteClient.getHeaders()\n'
    '\t\tlet result = try await _authenticate(email: email, password: password, anisetteHeaders: anisetteHeaders)\n',
    '\t\tlet (result, anisetteHeaders) = try await _authenticateWithNewIdentities(email: email, password: password)\n',
)

edit(
    f,
    '\tprivate func _authenticate(\n'
    '\t\temail: String,\n'
    '\t\tpassword: String,\n'
    '\t\tanisetteHeaders: [String: String]\n'
    '\t) async throws -> _AuthResult {\n',
    '\t/// GrandSlam turns down most new anisette identities before it looks at the\n'
    '\t/// account, with error -29004, and never takes a refused one again. Make a\n'
    '\t/// new identity and try again, up to `_maxAnisetteIdentities` times.\n'
    '\tprivate func _authenticateWithNewIdentities(\n'
    '\t\temail: String,\n'
    '\t\tpassword: String\n'
    '\t) async throws -> (result: _AuthResult, anisetteHeaders: [String: String]) {\n'
    '\t\tvar lastError: Error = AppStoreLoginError.environmentMismatch\n'
    '\t\tfor attempt in 1...Self._maxAnisetteIdentities {\n'
    '\t\t\tlet anisetteHeaders: [String: String]\n'
    '\t\t\tif attempt == 1 {\n'
    '\t\t\t\tanisetteHeaders = try await AnisetteRemoteClient.getHeaders()\n'
    '\t\t\t} else {\n'
    '\t\t\t\tLogger.misc.info("AppStore: Apple refused the anisette identity; trying a new one (\\(attempt)/\\(Self._maxAnisetteIdentities))")\n'
    '\t\t\t\tanisetteHeaders = try await AnisetteRemoteClient.getFreshHeaders()\n'
    '\t\t\t}\n'
    '\n'
    '\t\t\tdo {\n'
    '\t\t\t\tlet result = try await _authenticate(email: email, password: password, anisetteHeaders: anisetteHeaders)\n'
    '\t\t\t\tLogger.misc.info("AppStore: GrandSlam sign-in accepted on identity try \\(attempt)")\n'
    '\t\t\t\treturn (result, anisetteHeaders)\n'
    '\t\t\t} catch AppStoreLoginError.environmentMismatch {\n'
    '\t\t\t\tlastError = AppStoreLoginError.environmentMismatch\n'
    '\t\t\t}\n'
    '\t\t}\n'
    '\t\tthrow lastError\n'
    '\t}\n'
    '\n'
    '\tprivate func _authenticate(\n'
    '\t\temail: String,\n'
    '\t\tpassword: String,\n'
    '\t\tanisetteHeaders: [String: String]\n'
    '\t) async throws -> _AuthResult {\n',
)

edit(
    f,
    '\t\tswitch errorCode {\n'
    '\t\tcase -20101, -22406:\n'
    '\t\t\tthrow AppStoreLoginError.invalidCredentials\n',
    '\t\tswitch errorCode {\n'
    '\t\tcase -20101, -22406:\n'
    '\t\t\tthrow AppStoreLoginError.invalidCredentials\n'
    '\t\tcase -29004:\n'
    '\t\t\t// Apple refused this anisette identity; a new identity is the only way on.\n'
    '\t\t\tthrow AppStoreLoginError.environmentMismatch\n',
)

edit(
    f,
    '\t\trequest.setValue(Self._userAgent, forHTTPHeaderField: "User-Agent")\n'
    '\t\trequest.setValue(AnisetteRemoteClient.clientInfo(from: anisetteHeaders), forHTTPHeaderField: "X-MMe-Client-Info")\n',
    '\t\trequest.setValue(Self._userAgent, forHTTPHeaderField: "User-Agent")\n'
    '\t\t// Since 25 December 2026 Apple answers -20970 to a sign-in request that\n'
    '\t\t// does not name the app it comes from, before it checks the password.\n'
    '\t\t// Any non-empty name works; this names Feather.\n'
    '\t\trequest.setValue("Feather", forHTTPHeaderField: "X-Apple-Client-App-Name")\n'
    '\t\trequest.setValue("thewonderofyou.Feather", forHTTPHeaderField: "X-Apple-I-Client-Bundle-Id")\n'
    '\t\trequest.setValue(AnisetteRemoteClient.clientInfo(from: anisetteHeaders), forHTTPHeaderField: "X-MMe-Client-Info")\n',
)

# 2. AppStoreLoginProtocol.swift
f = "Feather/Backend/AppStore/AppStoreLoginProtocol.swift"

edit(
    f,
    'enum AppStoreLoginError: LocalizedError {\n\tcase invalidCredentials\n',
    'enum AppStoreLoginError: LocalizedError {\n\tcase invalidCredentials\n\tcase environmentMismatch\n',
)

edit(
    f,
    '\t\tcase .invalidCredentials:\n'
    '\t\t\treturn .localized("Invalid Apple ID or password.")\n',
    '\t\tcase .invalidCredentials:\n'
    '\t\t\treturn .localized("Invalid Apple ID or password.")\n'
    '\t\tcase .environmentMismatch:\n'
    '\t\t\treturn .localized("Apple refused this device\'s sign-in identity (error -29004). This is not about your password. Please try again later.")\n',
)

# 3. AppStoreAuthenticator.swift (the iTunes sign-in request that follows)
f = "Feather/Backend/AppStore/AppStoreAuthenticator.swift"

edit(
    f,
    '\t\trequest.setValue(AppStoreActionSigner.userAgent, forHTTPHeaderField: "User-Agent")\n'
    '\t\trequest.setValue(try signer.signature(for: bodyData), forHTTPHeaderField: "X-Apple-ActionSignature")\n',
    '\t\trequest.setValue(AppStoreActionSigner.userAgent, forHTTPHeaderField: "User-Agent")\n'
    '\t\t// Apple looks at a sign-in request that names its app as usual. Requests\n'
    '\t\t// that name none get -20970 since 25 December 2026. Any name works.\n'
    '\t\trequest.setValue("Feather", forHTTPHeaderField: "X-Apple-Client-App-Name")\n'
    '\t\trequest.setValue("thewonderofyou.Feather", forHTTPHeaderField: "X-Apple-I-Client-Bundle-Id")\n'
    '\t\trequest.setValue(try signer.signature(for: bodyData), forHTTPHeaderField: "X-Apple-ActionSignature")\n',
)

# 4. AnisetteRemoteClient.swift (fresh identity for the -29004 retry)
f = "Feather/Backend/AppStore/AnisetteRemoteClient.swift"

edit(
    f,
    '\tstatic func resetIdentity() {\n\t\t_Identity.delete()\n\t}\n',
    '\t/// Throws the stored identity away and makes a new one. Apple refuses most\n'
    '\t/// new identities at the first sign-in request (-29004) and keeps refusing a\n'
    '\t/// refused one, so a fresh identity is the only way on.\n'
    '\tstatic func getFreshHeaders() async throws -> [String: String] {\n'
    '\t\t_Identity.delete()\n'
    '\t\treturn try await getHeaders()\n'
    '\t}\n'
    '\n'
    '\tstatic func resetIdentity() {\n\t\t_Identity.delete()\n\t}\n',
)

print("sign-in fix applied")
