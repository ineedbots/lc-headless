#include "pch.hpp"
#include "Accounts/AccountLifecycle.hpp"

#include <catch2/catch_test_macros.hpp>

TEST_CASE("Lifecycle policy deadlines preserve their exact monotonic boundaries", "[Account][AccountPolicy]")
{
    const auto start = AccountLifecycle::Clock::time_point{} + 1h;
    auto lifecycle = AccountLifecycle{};
    lifecycle.Start();

    SECTION("idle begins on the first in-game observation")
    {
        CHECK_FALSE(lifecycle.IdleExpired(start, 30s));
        CHECK_FALSE(lifecycle.IdleExpired(start + 30s - 1ns, 30s));
        CHECK(lifecycle.IdleExpired(start + 30s, 30s));
        CHECK(lifecycle.IdleExpired(start + 30s + 1ns, 30s));
    }

    SECTION("disabled idle never expires")
    {
        CHECK_FALSE(lifecycle.IdleExpired(start, 0s));
        CHECK_FALSE(lifecycle.IdleExpired(start + 24h, 0s));
    }

    SECTION("kill grace expires at its deadline and stopping clears it")
    {
        lifecycle.Interrupt();
        lifecycle.BeginKillGrace(start + 30s);
        CHECK_FALSE(lifecycle.KillGraceExpired(start + 30s - 1ns));
        CHECK(lifecycle.KillGraceExpired(start + 30s));
        CHECK(lifecycle.KillGraceExpired(start + 30s + 1ns));
        lifecycle.BeginStopping();
        CHECK_FALSE(lifecycle.KillGraceExpired(start + 1h));
    }

    SECTION("relog delay starts after logout confirmation")
    {
        lifecycle.BeginRelog(30s);
        lifecycle.WaitAfterLogout(start + 1min);
        CHECK_FALSE(lifecycle.LoginDue(start + 90s - 1ns));
        CHECK(lifecycle.LoginDue(start + 90s));
        CHECK(lifecycle.LoginDue(start + 90s + 1ns));
        lifecycle.ResumeLogin();
        CHECK_FALSE(lifecycle.IsRelogging());
    }

    SECTION("recovery replaces a pending relog deadline")
    {
        lifecycle.BeginRelog(30s);
        lifecycle.WaitAfterLogout(start);
        lifecycle.WaitToRecover(start + 1min);
        CHECK_FALSE(lifecycle.LoginDue(start + 1min - 1ns));
        CHECK(lifecycle.LoginDue(start + 1min));
        CHECK(lifecycle.LoginDue(start + 1min + 1ns));
    }
}
