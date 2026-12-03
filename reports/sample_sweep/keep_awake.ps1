# Keeps Windows from sleeping while the given process is alive; power settings are not changed.
param([int]$WatchPid)

Add-Type -Namespace Win32 -Name Power -MemberDefinition @"
[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint flags);
"@
$continuous = [uint32]2147483648
$systemRequired = [uint32]1
[Win32.Power]::SetThreadExecutionState($continuous -bor $systemRequired) | Out-Null
while (Get-Process -Id $WatchPid -ErrorAction SilentlyContinue) {
    Start-Sleep -Seconds 60
}
[Win32.Power]::SetThreadExecutionState($continuous) | Out-Null
