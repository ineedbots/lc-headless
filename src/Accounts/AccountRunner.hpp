#pragma once

#include "../Cache/Type/GameCache_s.hpp"
#include "../Cache/ServerCrcCache.hpp"
#include "../Config/Type/AccountConfig_s.hpp"
#include "../Config/Type/Config_s.hpp"
#include "../Console/Type/ConsoleCommand_s.hpp"
#include "../Console/ConsoleInput.hpp"
#include "../Console/Logger.hpp"
#include "../Game/Net/LoginQueue.hpp"
#include "../Io/NetLoop.hpp"
#include "../Script/BotMessenger.hpp"
#include "../Script/ScriptRuntime.hpp"
#include "Account.hpp"
#include "AccountControl.hpp"
#include "AccountCommands.hpp"

// Every account's script loads on construction, so a broken script stops everything before the first login.
class AccountRunner : public AccountControl
{
public:
    using Clock = std::chrono::steady_clock;
    // Ctrl+C presses so far; each new one interrupts every account.
    using InterruptCount = std::function<u32()>;

    AccountRunner(std::shared_ptr<const Config_s> config, std::shared_ptr<const GameCache_s> cache, std::vector<AccountConfig_s> accounts, ScriptRuntime& runtime, std::shared_ptr<Logger> logger = Logger::GetDefault(), AccountOptions_s options = {}, std::shared_ptr<NetLoop> net = NetLoop::Create());

    AccountRunner(const AccountRunner&) = delete;
    AccountRunner& operator=(const AccountRunner&) = delete;

    // After an interrupt, accounts not yet started never are. True when every started account logged out cleanly.
    [[nodiscard]] bool Run(const InterruptCount& interrupts, ConsoleInput* console = nullptr, const std::function<void(bool)>& service = {}, const std::function<bool()>& hasIncoming = {}, const std::function<void()>& onStopping = {});
    // help, status, quit (or exit, which is a Ctrl+C), loglevel and say are the runner's own; any other command
    // goes to every running script that added it. "@<account> <command>" sends a line to one account, named by
    // its file or its username, in any case; quit then stops just that account.
    void HandleCommand(std::string_view line, std::shared_ptr<CommandExecution> execution = {}) override;

    void CloseNetwork();
    [[nodiscard]] std::size_t GetAccountCount() const override;
    [[nodiscard]] AccountStatus_s GetAccountStatus(std::size_t index) const override;
    [[nodiscard]] const Account& GetAccount(std::size_t index) const;

private:
    [[nodiscard]] std::shared_ptr<FleetDatabase> GetFleetDatabase(const std::filesystem::path& path);
    void StartNextLogin(Clock::time_point now);
    void InterruptAll();
    void Quit(Account* target);
    void Wait(Clock::time_point now) const;
    [[nodiscard]] bool LogOutcomes() const;

    std::shared_ptr<const Config_s> m_config;
    std::shared_ptr<const GameCache_s> m_cache;
    std::shared_ptr<Logger> m_logger;
    // Every account's connection runs on it, so a packet for any of them wakes the runner.
    std::shared_ptr<NetLoop> m_net;
    // Every account's login attempts take turns on it, so reconnects and relogins are spaced out as the first
    // logins are.
    std::shared_ptr<LoginQueue> m_loginQueue;
    // Retains successful endpoint responses across account lifetimes and reconnects.
    std::shared_ptr<ServerCrcCache> m_serverCrcCache;
    // Shared by accounts that use the same normalized database path; destroyed after the accounts.
    std::map<std::filesystem::path, std::shared_ptr<FleetDatabase>> m_fleetDatabases;
    // Declared before the accounts, which unregister from it as they go.
    BotMessenger m_messenger;
    std::vector<std::unique_ptr<Account>> m_accounts;
    AccountCommands m_commands;
    // How many of the accounts have had their turn to log in, and when the next one does.
    std::size_t m_loginTurns = 0;
    std::optional<Clock::time_point> m_nextLogin;
    // Accounts quit from the console before their turn, which never log in.
    std::unordered_set<const Account*> m_cancelled;
};
