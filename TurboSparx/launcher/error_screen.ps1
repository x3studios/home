param(
    [string]$RootPath = '',
    [string]$ErrorFile = 'runtime\startup_error.txt',
    [string]$LogFile = 'runtime\startup.log'
)

# TurboSparx setup error screen. run.bat writes runtime\startup_error.txt with
# the error code on line 1 and the message on line 2, then launches this WPF
# window. It shows the code, whether the problem is fixable locally, the fix
# steps, a copyable error report and a Discord report button.

$ErrorActionPreference = 'Stop'

if ($RootPath) {
    if ($ErrorFile -and -not [System.IO.Path]::IsPathRooted($ErrorFile)) { $ErrorFile = Join-Path $RootPath $ErrorFile }
    if ($LogFile -and -not [System.IO.Path]::IsPathRooted($LogFile)) { $LogFile = Join-Path $RootPath $LogFile }
}

$code = ''
$message = ''
try {
    if ($ErrorFile -and [System.IO.File]::Exists($ErrorFile)) {
        $lines = [System.IO.File]::ReadAllLines($ErrorFile, [System.Text.Encoding]::UTF8)
        if ($lines.Length -gt 0) { $code = $lines[0].Trim().TrimStart([char]0xFEFF) }
        if ($lines.Length -gt 1) { $message = $lines[1].Trim() }
    }
} catch { }
if ($code -notmatch '^TS-[0-9]{4}$') { $code = 'TS-1099' }
if (-not $message) { $message = 'TurboSparx stopped unexpectedly. Check runtime\startup.log for details.' }

$catalog = @{
    'TS-1001' = @{
        Title = 'Python setup failed'
        Fixable = $true
        Steps = @(
            'Check that this PC has an internet connection and that the download is not blocked by a proxy, firewall or school network.',
            'Close other setup windows, then relaunch run.bat. TurboSparx retries the official Python download three times before trying Windows Package Manager.',
            'If it still fails, open runtime\startup.log, look for the last download or installer error, and report the details on Discord.'
        )
    }
    'TS-1002' = @{
        Title = 'The Python installer could not complete'
        Fixable = $true
        Steps = @(
            'Close any other Python installer windows, then relaunch run.bat so TurboSparx can install its private copy of Python.',
            'Make sure the TurboSparx runtime folder is writable and that antivirus or Controlled folder access is not blocking python-installer.exe.',
            'If it still fails, report the error on Discord with the details below.'
        )
    }
    'TS-1003' = @{
        Title = 'The Python runtime is missing or cannot start'
        Fixable = $true
        Steps = @(
            'Delete the runtime\python folder so TurboSparx downloads and installs a fresh private Python runtime.',
            'Check that antivirus or Controlled folder access is not blocking runtime\python\python.exe, then relaunch run.bat.',
            'If it still fails, report the error on Discord with the details below.'
        )
    }
    'TS-1004' = @{
        Title = 'The isolated Python environment could not be created'
        Fixable = $true
        Steps = @(
            'Delete the runtime\venv folder, then relaunch run.bat so TurboSparx can recreate the isolated environment.',
            'Make sure there is free disk space and that the runtime folder is not read-only or locked by another program.',
            'If it still fails, report the error on Discord with the details below.'
        )
    }
    'TS-1005' = @{
        Title = 'The isolated Python environment could not start'
        Fixable = $true
        Steps = @(
            'Delete the runtime\venv folder and relaunch run.bat to rebuild it.',
            'Check that antivirus is not blocking runtime\venv\Scripts\python.exe.',
            'If it still fails, report the error on Discord with the details below.'
        )
    }
    'TS-1006' = @{
        Title = 'Could not download pip'
        Fixable = $true
        Steps = @(
            'Check the internet connection and relaunch run.bat; TurboSparx retries the pip download three times.',
            'Turn off any VPN, proxy or school filter that blocks get-pip.py, then try again.',
            'If it still fails, report the error on Discord with the details below.'
        )
    }
    'TS-1007' = @{
        Title = 'Could not install pip'
        Fixable = $true
        Steps = @(
            'Delete the runtime\venv folder, relaunch run.bat and let TurboSparx rebuild the environment and reinstall pip.',
            'Make sure antivirus or Controlled folder access is not blocking the runtime\venv folder.',
            'If it still fails, report the error on Discord with the details below.'
        )
    }
    'TS-1008' = @{
        Title = 'Could not install the required Python packages'
        Fixable = $true
        Steps = @(
            'Check the internet connection and free disk space, then relaunch run.bat; TurboSparx reinstalls the required packages.',
            'Turn off any VPN, proxy or school filter that blocks Python package downloads, then try again.',
            'If it still fails, report the error on Discord with the details below.'
        )
    }
    'TS-1009' = @{
        Title = 'No usable browser could be prepared'
        Fixable = $true
        Steps = @(
            'Install or repair a supported browser such as Microsoft Edge, Google Chrome, Brave or Firefox, then relaunch run.bat so TurboSparx can use it or its Chromium backup.',
            'If a browser is already installed, check that antivirus or a school policy is not blocking it.',
            'If it still fails, report the error on Discord with the details below.'
        )
    }
    'TS-1010' = @{
        Title = 'Could not download the interface icons'
        Fixable = $true
        Steps = @(
            'Check the internet connection and relaunch run.bat; TurboSparx retries the interface icon download from GitHub.',
            'Turn off any VPN, proxy or filter that blocks GitHub, then try again.',
            'If it still fails, report the error on Discord with the details below.'
        )
    }
    'TS-1011' = @{
        Title = 'TurboSparx stopped unexpectedly'
        Fixable = $false
        Steps = @(
            'This crash is not fixable locally. Report this error on the TurboSparx Discord using the button below.',
            'Use Copy details first and paste the copied report into your Discord message so the team can investigate the crash.'
        )
    }
    'TS-1012' = @{
        Title = 'TurboSparx installation files are incomplete'
        Fixable = $true
        Steps = @(
            'Re-extract the full TurboSparx ZIP into a normal writable folder such as Documents\TurboSparx. Never run from inside the ZIP or from Program Files.',
            'Keep run.bat, image.png, README.md, app\ and launcher\ together in the same folder.',
            'Relaunch run.bat from the freshly extracted folder.'
        )
    }
    'TS-1013' = @{
        Title = 'The previous version could not be restored'
        Fixable = $true
        Steps = @(
            'Download the latest TurboSparx ZIP from the Releases page and extract it into a normal writable folder such as Documents\TurboSparx.',
            'Copy your saved profiles.json, ai_config.json, usage.json and bookwork_codes.txt from the old folder into the new folder.',
            'Relaunch run.bat from the new folder; your saved profiles and data will be reused.'
        )
    }
    'TS-1099' = @{
        Title = 'TurboSparx could not start'
        Fixable = $false
        Steps = @(
            'This error is not fixable locally. Report it on the TurboSparx Discord using the button below.',
            'Use Copy details first and paste the copied report into your Discord message so the team can investigate.'
        )
    }
}

if (-not $catalog.ContainsKey($code)) { $code = 'TS-1099' }
$entry = $catalog[$code]
$title = [string]$entry.Title
$fixable = [bool]$entry.Fixable
$steps = @($entry.Steps)

$logTail = ''
try {
    if ($LogFile -and [System.IO.File]::Exists($LogFile)) {
        $fs = [System.IO.FileStream]::new($LogFile, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
        try {
            $sr = [System.IO.StreamReader]::new($fs, [System.Text.Encoding]::UTF8, $true)
            try { $rawLog = $sr.ReadToEnd() } finally { $sr.Dispose() }
        } finally { $fs.Dispose() }
        if ($rawLog.Length -gt 8000) { $rawLog = $rawLog.Substring($rawLog.Length - 8000) }
        $logTail = $rawLog.Trim()
    }
} catch { }
$fixableWord = 'no'
if ($fixable) { $fixableWord = 'yes' }
$detailsText = @(
    'TurboSparx setup error',
    ('Error code: ' + $code),
    ('Fixable locally: ' + $fixableWord),
    ('Message: ' + $message),
    '',
    'Startup log (last 8000 characters):',
    $(if ($logTail) { $logTail } else { '(startup log unavailable)' })
) -join "`r`n"

try {
    Add-Type -AssemblyName PresentationFramework
    Add-Type -AssemblyName PresentationCore
    Add-Type -AssemblyName WindowsBase
} catch { }

$ui = @'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="TurboSparx setup error"
        Width="560" SizeToContent="Height" MaxHeight="700"
        WindowStyle="None" AllowsTransparency="False" Background="#0d0d0d"
        ResizeMode="NoResize" WindowStartupLocation="CenterScreen" Topmost="True" ShowInTaskbar="True"
        FontFamily="Segoe UI" TextOptions.TextFormattingMode="Display">
  <Window.Resources>
    <Style x:Key="FlatButton" TargetType="Button">
      <Setter Property="Foreground" Value="#f5f5f5"/>
      <Setter Property="Background" Value="#141414"/>
      <Setter Property="BorderBrush" Value="#3a3a3a"/>
      <Setter Property="BorderThickness" Value="1"/>
      <Setter Property="Padding" Value="14,7"/>
      <Setter Property="FontFamily" Value="Segoe UI"/>
      <Setter Property="FontSize" Value="12"/>
      <Setter Property="Cursor" Value="Hand"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="Button">
            <Border x:Name="bd" Background="{TemplateBinding Background}" BorderBrush="{TemplateBinding BorderBrush}" BorderThickness="{TemplateBinding BorderThickness}" Padding="{TemplateBinding Padding}" CornerRadius="0">
              <ContentPresenter HorizontalAlignment="Center" VerticalAlignment="Center"/>
            </Border>
            <ControlTemplate.Triggers>
              <Trigger Property="IsMouseOver" Value="True">
                <Setter TargetName="bd" Property="Background" Value="#1f1f1f"/>
                <Setter TargetName="bd" Property="BorderBrush" Value="#7a7a7a"/>
              </Trigger>
              <Trigger Property="IsPressed" Value="True">
                <Setter TargetName="bd" Property="Background" Value="#2a2a2a"/>
              </Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>
    <Style x:Key="FlatTextBox" TargetType="TextBox">
      <Setter Property="Foreground" Value="#c8c8c8"/>
      <Setter Property="Background" Value="#080808"/>
      <Setter Property="BorderBrush" Value="#2a2a2a"/>
      <Setter Property="BorderThickness" Value="1"/>
      <Setter Property="Padding" Value="8"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="TextBox">
            <Border Background="{TemplateBinding Background}" BorderBrush="{TemplateBinding BorderBrush}" BorderThickness="{TemplateBinding BorderThickness}" Padding="{TemplateBinding Padding}" CornerRadius="0">
              <ScrollViewer x:Name="PART_ContentHost" Focusable="False"
                            HorizontalScrollBarVisibility="{TemplateBinding HorizontalScrollBarVisibility}"
                            VerticalScrollBarVisibility="{TemplateBinding VerticalScrollBarVisibility}"/>
            </Border>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>
  </Window.Resources>
  <Border Background="#0d0d0d" BorderBrush="#3a3a3a" BorderThickness="1" Padding="22,16,22,16" CornerRadius="0">
    <StackPanel>
      <Grid>
        <Grid.ColumnDefinitions>
          <ColumnDefinition Width="*"/>
          <ColumnDefinition Width="Auto"/>
        </Grid.ColumnDefinitions>
        <TextBlock Text="TURBOSPARX SETUP ERROR" FontSize="10" FontWeight="SemiBold" Foreground="#808080" VerticalAlignment="Center"/>
        <Border Grid.Column="1" Background="#141414" BorderBrush="#3a3a3a" BorderThickness="1" Padding="8,2" CornerRadius="0">
          <TextBlock x:Name="CodeText" FontFamily="Consolas" FontSize="11" FontWeight="Bold" Foreground="#d0d0d0"/>
        </Border>
      </Grid>
      <TextBlock x:Name="TitleText" FontSize="19" FontWeight="SemiBold" Foreground="#f5f5f5" TextWrapping="Wrap" Margin="0,10,0,0"/>
      <Border x:Name="FixableBadge" HorizontalAlignment="Left" Margin="0,8,0,0" Padding="8,3" BorderThickness="1" CornerRadius="0">
        <TextBlock x:Name="FixableText" FontSize="11" FontWeight="SemiBold"/>
      </Border>
      <TextBlock x:Name="MessageText" FontSize="12.5" LineHeight="18" Foreground="#cfcfcf" TextWrapping="Wrap" Margin="0,10,0,0"/>
      <TextBlock x:Name="FixHeading" Text="How to fix" FontSize="11" FontWeight="SemiBold" Foreground="#9a9a9a" Margin="0,12,0,0"/>
      <StackPanel x:Name="StepsPanel" Margin="0,5,0,0"/>
      <TextBlock Text="Error details (select and copy)" FontSize="11" FontWeight="SemiBold" Foreground="#9a9a9a" Margin="0,12,0,4"/>
      <TextBox x:Name="DetailsBox" Style="{StaticResource FlatTextBox}" IsReadOnly="True" AcceptsReturn="True" TextWrapping="Wrap" VerticalScrollBarVisibility="Auto" Height="112"
               Background="#080808" Foreground="#c8c8c8" BorderBrush="#2a2a2a" BorderThickness="1" Padding="8" FontFamily="Consolas" FontSize="11"
               IsReadOnlyCaretVisible="False" SelectionBrush="#f2f2f2"/>
      <DockPanel Margin="0,9,0,0" LastChildFill="False">
        <Button x:Name="CopyButton" DockPanel.Dock="Left" Style="{StaticResource FlatButton}" Content="Copy details"/>
        <Button x:Name="CloseButton" DockPanel.Dock="Right" Style="{StaticResource FlatButton}" Content="Close"/>
      </DockPanel>
      <Border Background="#0a0a0a" BorderBrush="#2a2a2a" BorderThickness="1" Padding="10" Margin="0,10,0,0" CornerRadius="0">
        <Grid>
          <Grid.ColumnDefinitions>
            <ColumnDefinition Width="Auto"/>
            <ColumnDefinition Width="*"/>
          </Grid.ColumnDefinitions>
          <Button x:Name="DiscordButton" Grid.Column="0" Width="44" Height="44" Padding="0" Background="#111111" BorderBrush="#363636" BorderThickness="1" Style="{StaticResource FlatButton}"
                  ToolTip="Report this error on Discord" AutomationProperties.Name="Report this error on Discord">
            <Viewbox Width="22" Height="22">
              <Path Fill="#bdbdbd" Data="M20.317 4.3698a19.7913 19.7913 0 00-4.8851-1.5152.0741.0741 0 00-.0785.0371c-.211.3753-.4447.8648-.6083 1.2495-1.8447-.2762-3.68-.2762-5.4868 0-.1636-.3933-.4058-.8742-.6177-1.2495a.077.077 0 00-.0785-.037 19.7363 19.7363 0 00-4.8852 1.515.0699.0699 0 00-.0321.0277C.5334 9.0458-.319 13.5799.0992 18.0578a.0824.0824 0 00.0312.0561c2.0528 1.5076 4.0413 2.4228 5.9929 3.0294a.0777.0777 0 00.0842-.0276c.4616-.6304.8731-1.2952 1.226-1.9942a.076.076 0 00-.0416-.1057c-.6528-.2476-1.2743-.5495-1.8722-.8923a.077.077 0 01-.0076-.1277c.1258-.0943.2517-.1923.3718-.2914a.0743.0743 0 01.0776-.0105c3.9278 1.7933 8.18 1.7933 12.0614 0a.0739.0739 0 01.0785.0095c.1202.099.246.1981.3728.2924a.077.077 0 01-.0066.1276 12.2986 12.2986 0 01-1.873.8914.0766.0766 0 00-.0407.1067c.3604.698.7719 1.3628 1.225 1.9932a.076.076 0 00.0842.0286c1.961-.6067 3.9495-1.5219 6.0023-3.0294a.077.077 0 00.0313-.0552c.5004-5.177-.8382-9.6739-3.5485-13.6604a.061.061 0 00-.0312-.0286zM8.02 15.3312c-1.1825 0-2.1569-1.0857-2.1569-2.419 0-1.3332.9555-2.4189 2.157-2.4189 1.2108 0 2.1757 1.0952 2.1568 2.419 0 1.3332-.9555 2.4189-2.1569 2.4189zm7.9748 0c-1.1825 0-2.1569-1.0857-2.1569-2.419 0-1.3332.9554-2.4189 2.1569-2.4189 1.2108 0 2.1757 1.0952 2.1568 2.419 0 1.3332-.946 2.4189-2.1568 2.4189Z"/>
            </Viewbox>
          </Button>
          <TextBlock x:Name="DiscordHint" Grid.Column="1" Margin="12,0,0,0" VerticalAlignment="Center" FontSize="11.5" LineHeight="17" Foreground="#bdbdbd" TextWrapping="Wrap"/>
        </Grid>
      </Border>
    </StackPanel>
  </Border>
</Window>
'@

$window = [System.Windows.Markup.XamlReader]::Parse($ui)
$codeText = $window.FindName('CodeText')
$titleText = $window.FindName('TitleText')
$fixableBadge = $window.FindName('FixableBadge')
$fixableText = $window.FindName('FixableText')
$messageText = $window.FindName('MessageText')
$fixHeading = $window.FindName('FixHeading')
$stepsPanel = $window.FindName('StepsPanel')
$detailsBox = $window.FindName('DetailsBox')
$copyButton = $window.FindName('CopyButton')
$closeButton = $window.FindName('CloseButton')
$discordButton = $window.FindName('DiscordButton')
$discordHint = $window.FindName('DiscordHint')

$brushConverter = New-Object System.Windows.Media.BrushConverter
$dimBrush = $brushConverter.ConvertFromString('#9a9a9a')
$textBrush = $brushConverter.ConvertFromString('#e0e0e0')

$codeText.Text = $code
$titleText.Text = $title
$messageText.Text = $message
if ($fixable) {
    $fixableText.Text = 'Fixable locally'
    $fixableBadge.Background = $brushConverter.ConvertFromString('#f2f2f2')
    $fixableBadge.BorderBrush = $brushConverter.ConvertFromString('#f2f2f2')
    $fixableText.Foreground = $brushConverter.ConvertFromString('#0a0a0a')
    $discordHint.Text = 'Still stuck after trying these steps? Report this error on the TurboSparx Discord so we can help. Use Copy details first, then paste the report into your message.'
} else {
    $fixableText.Text = 'Not fixable locally'
    $fixableBadge.Background = $brushConverter.ConvertFromString('#171717')
    $fixableBadge.BorderBrush = $brushConverter.ConvertFromString('#bdbdbd')
    $fixableText.Foreground = $brushConverter.ConvertFromString('#ffe27a')
    $discordHint.Text = 'This error is not fixable locally. Report it on the TurboSparx Discord using the button beside this text, and paste the copied details into your message.'
}

$stepsPanel.Children.Clear()
$stepIndex = 1
foreach ($step in $steps) {
    $row = New-Object System.Windows.Controls.Grid
    $row.Margin = New-Object System.Windows.Thickness(0, 3, 0, 0)
    $colNum = New-Object System.Windows.Controls.ColumnDefinition
    $colNum.Width = New-Object System.Windows.GridLength(22)
    $colText = New-Object System.Windows.Controls.ColumnDefinition
    $colText.Width = New-Object System.Windows.GridLength(1, [System.Windows.GridUnitType]::Star)
    $row.ColumnDefinitions.Add($colNum)
    $row.ColumnDefinitions.Add($colText)
    $numEl = New-Object System.Windows.Controls.TextBlock
    $numEl.Text = ('' + $stepIndex + '.')
    $numEl.FontFamily = New-Object System.Windows.Media.FontFamily('Consolas')
    $numEl.FontSize = 11.5
    $numEl.Foreground = $dimBrush
    [System.Windows.Controls.Grid]::SetColumn($numEl, 0)
    $textEl = New-Object System.Windows.Controls.TextBlock
    $textEl.Text = [string]$step
    $textEl.FontSize = 12
    $textEl.LineHeight = 17
    $textEl.TextWrapping = [System.Windows.TextWrapping]::Wrap
    $textEl.Foreground = $textBrush
    [System.Windows.Controls.Grid]::SetColumn($textEl, 1)
    [void]$row.Children.Add($numEl)
    [void]$row.Children.Add($textEl)
    [void]$stepsPanel.Children.Add($row)
    $stepIndex += 1
}

$script:detailsText = $detailsText
$detailsBox.Text = $detailsText

$copyButton.Add_Click({
    try {
        [System.Windows.Clipboard]::SetText($script:detailsText)
        $copyButton.Content = 'Copied'
    } catch {
        $copyButton.Content = 'Press Ctrl+C'
        try { [void]$detailsBox.Focus(); $detailsBox.SelectAll() } catch { }
    }
})
$closeButton.Add_Click({ $window.Close() })
$discordButton.Add_Click({
    try { Start-Process -FilePath 'https://discord.gg/zY4wkTTwsG' } catch { }
})
$window.Add_KeyDown({
    param($sender, $e)
    if ($e.Key -eq [System.Windows.Input.Key]::Escape) { $window.Close() }
})
$window.Add_MouseLeftButtonDown({
    param($sender, $e)
    if ($e.ButtonState -eq [System.Windows.Input.MouseButtonState]::Pressed) {
        try { $window.DragMove() } catch { }
    }
})
$window.Add_Loaded({
    try { [void]$closeButton.Focus() } catch { }
})

[void]$window.ShowDialog()
