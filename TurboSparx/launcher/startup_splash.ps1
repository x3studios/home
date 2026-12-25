[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$StatusFile,
    [Parameter(Mandatory=$true)][string]$ControlFile,
    [Parameter(Mandatory=$true)][string]$RootPath
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationFramework,PresentationCore,WindowsBase,System.Xaml

# Dynamic ASCII inverted installer splash palette (monochrome only):
#   bg #050505 | panel #0b0b0b | elevated #0f0f0f | hover #1a1a1a
#   border #262626 | border-strong #343434 | muted #8a8a8a | secondary #a3a3a3
#   text #f5f5f5 | accent #f2f2f2 | white #ffffff
[xml]$xaml = @'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="TurboSparx Setup" Width="624" Height="388" WindowStartupLocation="CenterScreen"
        ResizeMode="NoResize" WindowStyle="None" AllowsTransparency="True" Background="Transparent"
        ShowInTaskbar="True" FontFamily="Segoe UI Variable Text, Segoe UI" UseLayoutRounding="True"
        SnapsToDevicePixels="True" TextOptions.TextFormattingMode="Display">
  <Window.Resources>
    <SolidColorBrush x:Key="ProgressBrush" Color="#F2F2F2"/>
    <SolidColorBrush x:Key="SuccessBrush" Color="#FFFFFF"/>
    <SolidColorBrush x:Key="ErrorBrush" Color="#8A8A8A"/>
    <SolidColorBrush x:Key="NeutralTrackBrush" Color="#141414"/>

    <Style x:Key="TsProgressStyle" TargetType="{x:Type ProgressBar}">
      <Setter Property="Height" Value="8"/>
      <Setter Property="Background" Value="{StaticResource NeutralTrackBrush}"/>
      <Setter Property="Foreground" Value="{StaticResource ProgressBrush}"/>
      <Setter Property="BorderThickness" Value="0"/>
      <Setter Property="IsIndeterminate" Value="False"/>
      <Setter Property="SnapsToDevicePixels" Value="True"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="{x:Type ProgressBar}">
            <Grid x:Name="PART_Track" Background="Transparent" ClipToBounds="True">
              <Border x:Name="TrackFill" CornerRadius="0" Background="{TemplateBinding Background}"
                      BorderBrush="#2C2C2C" BorderThickness="1"/>
              <Border x:Name="PART_Indicator" CornerRadius="0" Margin="0" HorizontalAlignment="Left"
                      Background="{TemplateBinding Foreground}"/>
            </Grid>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>

    <Style x:Key="TsButton" TargetType="{x:Type Button}">
      <Setter Property="Height" Value="34"/>
      <Setter Property="MinWidth" Value="86"/>
      <Setter Property="Padding" Value="15,0"/>
      <Setter Property="FontSize" Value="12"/>
      <Setter Property="FontWeight" Value="Medium"/>
      <Setter Property="Foreground" Value="#F5F5F5"/>
      <Setter Property="Background" Value="#0E0E0E"/>
      <Setter Property="BorderBrush" Value="#343434"/>
      <Setter Property="BorderThickness" Value="1"/>
      <Setter Property="Cursor" Value="Hand"/>
      <Setter Property="FocusVisualStyle" Value="{x:Null}"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="{x:Type Button}">
            <Border x:Name="BtnBorder" CornerRadius="0" Background="{TemplateBinding Background}"
                    BorderBrush="{TemplateBinding BorderBrush}" BorderThickness="{TemplateBinding BorderThickness}"
                    SnapsToDevicePixels="True">
              <ContentPresenter HorizontalAlignment="Center" VerticalAlignment="Center" Margin="{TemplateBinding Padding}"
                                RecognizesAccessKey="True"/>
            </Border>
            <ControlTemplate.Triggers>
              <Trigger Property="IsMouseOver" Value="True">
                <Setter TargetName="BtnBorder" Property="Background" Value="#1A1A1A"/>
                <Setter TargetName="BtnBorder" Property="BorderBrush" Value="#606060"/>
              </Trigger>
              <Trigger Property="IsPressed" Value="True">
                <Setter TargetName="BtnBorder" Property="Background" Value="#121212"/>
                <Setter TargetName="BtnBorder" Property="BorderBrush" Value="#484848"/>
              </Trigger>
              <Trigger Property="IsEnabled" Value="False">
                <Setter TargetName="BtnBorder" Property="Opacity" Value="0.4"/>
              </Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>

    <Style x:Key="TsAccentButton" TargetType="{x:Type Button}" BasedOn="{StaticResource TsButton}">
      <Setter Property="Foreground" Value="#090909"/>
      <Setter Property="Background" Value="#F2F2F2"/>
      <Setter Property="BorderBrush" Value="#F2F2F2"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="{x:Type Button}">
            <Border x:Name="BtnBorder" CornerRadius="0" Background="{TemplateBinding Background}"
                    BorderBrush="{TemplateBinding BorderBrush}" BorderThickness="{TemplateBinding BorderThickness}"
                    SnapsToDevicePixels="True">
              <ContentPresenter HorizontalAlignment="Center" VerticalAlignment="Center" Margin="{TemplateBinding Padding}"
                                RecognizesAccessKey="True"/>
            </Border>
            <ControlTemplate.Triggers>
              <Trigger Property="IsMouseOver" Value="True">
                <Setter TargetName="BtnBorder" Property="Background" Value="#DCDCDC"/>
                <Setter TargetName="BtnBorder" Property="BorderBrush" Value="#DCDCDC"/>
              </Trigger>
              <Trigger Property="IsPressed" Value="True">
                <Setter TargetName="BtnBorder" Property="Background" Value="#C8C8C8"/>
                <Setter TargetName="BtnBorder" Property="BorderBrush" Value="#C8C8C8"/>
              </Trigger>
              <Trigger Property="IsEnabled" Value="False">
                <Setter TargetName="BtnBorder" Property="Opacity" Value="0.4"/>
              </Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>

    <Style x:Key="TsQuietButton" TargetType="{x:Type Button}" BasedOn="{StaticResource TsButton}">
      <Setter Property="Foreground" Value="#D6D6D6"/>
      <Setter Property="Background" Value="#0B0B0B"/>
      <Setter Property="BorderBrush" Value="#4A4A4A"/>
    </Style>
  </Window.Resources>

  <Grid>
    <Border Margin="14" CornerRadius="0" Background="#050505" BorderBrush="#262626" BorderThickness="1">
      <Border.Effect>
        <DropShadowEffect BlurRadius="34" ShadowDepth="10" Direction="270" Opacity="0.62" Color="#000000"/>
      </Border.Effect>
      <Grid ClipToBounds="True">
        <Canvas x:Name="AsciiCanvas" IsHitTestVisible="False" ClipToBounds="True"/>
        <Grid Margin="28,24,28,22">
          <Grid.RowDefinitions>
            <RowDefinition Height="Auto"/>
            <RowDefinition Height="18"/>
            <RowDefinition Height="Auto"/>
            <RowDefinition Height="*"/>
            <RowDefinition Height="Auto"/>
          </Grid.RowDefinitions>

          <Grid Grid.Row="0" Background="Transparent">
            <Grid.ColumnDefinitions>
              <ColumnDefinition Width="Auto"/>
              <ColumnDefinition Width="*"/>
            </Grid.ColumnDefinitions>
            <Border x:Name="BrandTile" Width="54" Height="54" CornerRadius="0" Background="#0F0F0F"
                    BorderBrush="#303030" BorderThickness="1" Margin="0,0,14,0" ClipToBounds="True">
              <Grid>
                <Image x:Name="BrandImage" Stretch="UniformToFill" Visibility="Collapsed"/>
                <TextBlock x:Name="BrandFallback" Text="TS" Foreground="#F2F2F2" FontSize="19" FontWeight="SemiBold"
                           FontFamily="Cascadia Mono, Consolas" HorizontalAlignment="Center" VerticalAlignment="Center"
                           Margin="0,-1,0,0"/>
              </Grid>
            </Border>
            <StackPanel Grid.Column="1" VerticalAlignment="Center">
              <TextBlock Text="TurboSparx" Foreground="#F5F5F5" FontSize="21" FontWeight="SemiBold"/>
              <TextBlock Text="Preparing your study workspace" Foreground="#A3A3A3" FontSize="11.5" Margin="0,2,0,0"/>
            </StackPanel>
          </Grid>

          <Border Grid.Row="2" CornerRadius="0" Background="#E60B0B0B" BorderBrush="#262626" BorderThickness="1"
                  Padding="16,14,16,14">
            <StackPanel>
              <Grid Margin="0,0,0,8">
                <Grid.ColumnDefinitions>
                  <ColumnDefinition Width="*"/>
                  <ColumnDefinition Width="Auto"/>
                </Grid.ColumnDefinitions>
                <Border HorizontalAlignment="Left" Background="#141414" BorderBrush="#2C2C2C" BorderThickness="1"
                        Padding="7,2,7,3">
                  <TextBlock x:Name="StatusTag" Text="INSTALLING" Foreground="#C8C8C8" FontSize="8.5"
                             FontWeight="Medium" FontFamily="Cascadia Mono, Consolas"/>
                </Border>
                <TextBlock Grid.Column="1" Text="OVERALL PROGRESS" Foreground="#5F5F5F" FontSize="8.5"
                           FontFamily="Cascadia Mono, Consolas" VerticalAlignment="Center"/>
              </Grid>

              <TextBlock x:Name="StageText" Text="Starting the setup engine" Foreground="#F5F5F5" FontSize="14"
                         FontWeight="SemiBold" TextTrimming="CharacterEllipsis" Margin="0,0,0,12"/>

              <Grid Margin="0,0,0,10">
                <Grid.ColumnDefinitions>
                  <ColumnDefinition Width="*"/>
                  <ColumnDefinition Width="Auto"/>
                </Grid.ColumnDefinitions>
                <ProgressBar x:Name="OverallBar" Style="{StaticResource TsProgressStyle}" Height="8"
                             Foreground="{StaticResource ProgressBrush}" Minimum="0" Maximum="100" Value="0"
                             VerticalAlignment="Center"/>
                <TextBlock x:Name="OverallLabel" Grid.Column="1" Text="0%" Foreground="#F5F5F5" FontSize="12"
                           FontWeight="Medium" FontFamily="Cascadia Mono, Consolas" MinWidth="46"
                           TextAlignment="Right" Margin="14,0,0,0" VerticalAlignment="Center"/>
              </Grid>

              <Grid>
                <Grid.ColumnDefinitions>
                  <ColumnDefinition Width="*"/>
                  <ColumnDefinition Width="Auto"/>
                </Grid.ColumnDefinitions>
                <TextBlock x:Name="DetailText" Text="Preparing required components" Foreground="#9A9A9A" FontSize="10"
                           FontFamily="Cascadia Mono, Consolas" TextTrimming="CharacterEllipsis" VerticalAlignment="Center"
                           Margin="0,0,12,0"/>
                <TextBlock x:Name="BytesText" Grid.Column="1" Text="" Foreground="#BDBDBD" FontSize="10"
                           FontFamily="Cascadia Mono, Consolas" TextAlignment="Right" VerticalAlignment="Center"/>
              </Grid>
            </StackPanel>
          </Border>

          <Grid Grid.Row="4">
            <Grid.ColumnDefinitions>
              <ColumnDefinition Width="*"/>
              <ColumnDefinition Width="Auto"/>
            </Grid.ColumnDefinitions>
            <TextBlock x:Name="FootText" Text="You can pause or cancel setup at any time." Foreground="#8A8A8A"
                       FontSize="10.5" VerticalAlignment="Center" TextTrimming="CharacterEllipsis" Margin="0,0,14,0"/>
            <StackPanel Grid.Column="1" Orientation="Horizontal">
              <Button x:Name="PauseButton" Content="Pause" Style="{StaticResource TsAccentButton}" Margin="0,0,8,0"/>
              <Button x:Name="CancelButton" Content="Cancel" Style="{StaticResource TsQuietButton}"/>
            </StackPanel>
          </Grid>
        </Grid>
      </Grid>
    </Border>
  </Grid>
</Window>
'@

$reader = New-Object System.Xml.XmlNodeReader $xaml
$window = [Windows.Markup.XamlReader]::Load($reader)
$brandImage = $window.FindName('BrandImage')
$brandFallback = $window.FindName('BrandFallback')
$optionalBrandPath = Join-Path $RootPath 'image.png'
if ([System.IO.File]::Exists($optionalBrandPath)) {
    try {
        $bitmap = New-Object System.Windows.Media.Imaging.BitmapImage
        $bitmap.BeginInit()
        $bitmap.CacheOption = [System.Windows.Media.Imaging.BitmapCacheOption]::OnLoad
        $bitmap.DecodePixelWidth = 160
        $bitmap.UriSource = [Uri]::new([System.IO.Path]::GetFullPath($optionalBrandPath), [UriKind]::Absolute)
        $bitmap.EndInit()
        $bitmap.Freeze()
        $brandImage.Source = $bitmap
        $brandImage.Visibility = 'Visible'
        $brandFallback.Visibility = 'Collapsed'
        $brandTile = $window.FindName('BrandTile')
        if ($brandTile) {
            $brandTile.BorderThickness = [System.Windows.Thickness]::new(0)
            $brandTile.BorderBrush = [System.Windows.Media.Brushes]::Transparent
            $brandTile.Background = [System.Windows.Media.Brushes]::Transparent
        }
    } catch { }
}

$asciiCanvas = $window.FindName('AsciiCanvas')
$statusTag = $window.FindName('StatusTag')
$stageText = $window.FindName('StageText')
$overallBar = $window.FindName('OverallBar')
$overallLabel = $window.FindName('OverallLabel')
$detailText = $window.FindName('DetailText')
$bytesText = $window.FindName('BytesText')
$footText = $window.FindName('FootText')
$pauseButton = $window.FindName('PauseButton')
$cancelButton = $window.FindName('CancelButton')

$progressBrush = $window.Resources['ProgressBrush']
$successBrush = $window.Resources['SuccessBrush']
$errorBrush = $window.Resources['ErrorBrush']
$accentButtonStyle = $window.Resources['TsAccentButton']
$brushConverter = New-Object System.Windows.Media.BrushConverter
$textBrush = $brushConverter.ConvertFromString('#F5F5F5')
$errorTextBrush = $brushConverter.ConvertFromString('#FFFFFF')

$script:asciiRows = 0
$script:asciiCols = 0
$script:asciiStarted = [DateTime]::UtcNow
$script:lastAsciiFrame = [DateTime]::MinValue
$script:asciiRowBlocks = New-Object 'System.Collections.Generic.List[System.Windows.Controls.TextBlock]'
$script:asciiGlyphs = ' .:-=+*#%@'

function Initialize-AsciiArt {
    if (-not $asciiCanvas) { return }
    $asciiCanvas.Children.Clear()
    $script:asciiRowBlocks.Clear()
    $width = [double]$asciiCanvas.ActualWidth
    $height = [double]$asciiCanvas.ActualHeight
    if ($width -le 0) { $width = 594.0 }
    if ($height -le 0) { $height = 356.0 }
    $cellWidth = 19.0
    $cellHeight = 17.0
    $script:asciiCols = [int][Math]::Ceiling($width / $cellWidth) + 1
    $script:asciiRows = [int][Math]::Ceiling($height / $cellHeight) + 1
    $asciiBrush = $brushConverter.ConvertFromString('#C8C8C8')
    try { $asciiBrush.Freeze() } catch { }
    $fontFamily = [System.Windows.Media.FontFamily]::new('Cascadia Mono, Consolas, Courier New')
    for ($r = 0; $r -lt $script:asciiRows; $r++) {
        $block = New-Object System.Windows.Controls.TextBlock
        $block.FontFamily = $fontFamily
        $block.FontSize = 11.0
        $block.Foreground = $asciiBrush
        $block.Opacity = 0.08
        $block.Text = ''
        [System.Windows.Controls.Canvas]::SetLeft($block, 4.0)
        [System.Windows.Controls.Canvas]::SetTop($block, 2.0 + ($r * $cellHeight))
        [void]$asciiCanvas.Children.Add($block)
        $script:asciiRowBlocks.Add($block)
    }
    $script:asciiStarted = [DateTime]::UtcNow
    $script:lastAsciiFrame = [DateTime]::MinValue
}

function Update-AsciiArt {
    if ($script:asciiRows -le 0 -or $script:asciiCols -le 0) { return }
    $t = ([DateTime]::UtcNow - $script:asciiStarted).TotalSeconds * 0.55
    $glyphs = $script:asciiGlyphs
    $glyphMax = $glyphs.Length - 1
    for ($r = 0; $r -lt $script:asciiRows; $r++) {
        $row = New-Object System.Text.StringBuilder
        for ($c = 0; $c -lt $script:asciiCols; $c++) {
            $value = ([Math]::Sin(($c * 0.16) + ($t * 1.3)) +
                      [Math]::Cos(($r * 0.21) - ($t * 0.9)) +
                      [Math]::Sin((($c + $r) * 0.11) + ($t * 0.7))) / 3.0
            $norm = ($value + 1.0) * 0.5
            $glyph = ' '
            if ($norm -ge 0.30) {
                $index = [int][Math]::Floor($norm * $glyphMax)
                if ($index -gt $glyphMax) { $index = $glyphMax }
                if ($index -lt 1) { $index = 1 }
                $glyph = $glyphs[$index]
            }
            [void]$row.Append($glyph)
            [void]$row.Append('  ')
        }
        $textBlock = $script:asciiRowBlocks[$r]
        $textBlock.Text = $row.ToString()
        $glow = 0.5 + (0.5 * [Math]::Sin(($r * 0.34) + ($t * 0.9)))
        $textBlock.Opacity = 0.035 + (0.075 * $glow)
    }
}

function Get-IdleFootText {
    if ($script:controlPending -eq 'PAUSE') { return 'Waiting for the setup worker to pause safely.' }
    if ($script:controlPending -eq 'RESUME') { return 'Waiting for the setup worker to resume.' }
    if ($script:paused) { return 'Setup paused. Choose Resume to continue.' }
    return 'You can pause or cancel setup at any time.'
}

function Set-CloseAction {
    $cancelButton.Content = 'Close'
    $cancelButton.IsEnabled = $true
    $cancelButton.Style = $accentButtonStyle
}

$timer = New-Object Windows.Threading.DispatcherTimer
$timer.Interval = [TimeSpan]::FromMilliseconds(45)
$script:closingByReady = $false
$script:cancelRequested = $false
$script:paused = $false
$script:cancelSince = $null
$script:readySince = $null
$script:failedSince = $null
$script:targetOverall = 0.0
$script:displayOverall = 0.0
$script:lastStatusRead = [DateTime]::MinValue
$script:isFailedOrCancelled = $false
$script:isReady = $false
$script:controlPending = ''
$script:controlRequestedAt = $null

function Write-Control([string]$Value) {
    $temporary = $null
    try {
        $dir = [System.IO.Path]::GetDirectoryName($ControlFile)
        if ($dir) { [void][System.IO.Directory]::CreateDirectory($dir) }
        $temporary = $ControlFile + '.' + $PID + '.tmp'
        [System.IO.File]::WriteAllText($temporary, $Value, [System.Text.Encoding]::ASCII)
        Move-Item -LiteralPath $temporary -Destination $ControlFile -Force -ErrorAction Stop
        return $true
    } catch {
        if ($temporary) { Remove-Item -LiteralPath $temporary -Force -ErrorAction SilentlyContinue }
        return $false
    }
}

function Remove-InstallerBitsJobs {
    try {
        if (-not (Get-Command 'Get-BitsTransfer' -ErrorAction SilentlyContinue)) { return }
        $runtime = Join-Path $RootPath 'runtime'
        $displayName = 'TurboSparx setup [' + $runtime + ']'
        foreach ($job in @(Get-BitsTransfer -ErrorAction SilentlyContinue | Where-Object { $_.DisplayName -eq $displayName })) {
            Remove-BitsTransfer -BitsJob $job -Confirm:$false -ErrorAction SilentlyContinue
        }
    } catch { }
}

function Stop-WorkerTree {
    try {
        $rootFull = [System.IO.Path]::GetFullPath($RootPath).TrimEnd('\')
        $escaped = [regex]::Escape($rootFull)
        $matches = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
            $_.ProcessId -ne $PID -and $_.CommandLine -and $_.CommandLine -match $escaped -and $_.CommandLine -match 'run\.bat'
        }
        foreach ($proc in $matches) {
            try { Start-Process -FilePath "$env:SystemRoot\System32\taskkill.exe" -ArgumentList @('/PID',[string]$proc.ProcessId,'/T','/F') -WindowStyle Hidden -Wait | Out-Null } catch { }
        }
    } catch { }
    Remove-InstallerBitsJobs
}

function Complete-PendingResume {
    if ($script:controlPending -ne 'RESUME' -and -not $script:paused) { return }
    $script:controlPending = ''
    $script:controlRequestedAt = $null
    $script:paused = $false
    $pauseButton.Content = 'Pause'
    $pauseButton.IsEnabled = $true
    $overallBar.Foreground = $progressBrush
    $statusTag.Text = 'INSTALLING'
}

$timer.Add_Tick({
    $now = [DateTime]::UtcNow

    # Animate the ASCII glyph field behind the translucent surfaces.
    if (($now - $script:lastAsciiFrame).TotalMilliseconds -ge 150) {
        $script:lastAsciiFrame = $now
        Update-AsciiArt
    }

    # Poll the status file every ~180 ms while animating the bar every 45 ms.
    if (($now - $script:lastStatusRead).TotalMilliseconds -ge 180) {
        $script:lastStatusRead = $now
        $line = ''
        try {
            if ([System.IO.File]::Exists($StatusFile)) {
                $fs = [System.IO.FileStream]::new($StatusFile, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
                try {
                    $sr = [System.IO.StreamReader]::new($fs, [System.Text.Encoding]::UTF8, $true)
                    try { $line = $sr.ReadToEnd().Trim() } finally { $sr.Dispose() }
                } finally { $fs.Dispose() }
            }
        } catch { }

        if ($line -and -not $script:isFailedOrCancelled) {
            $parts = $line -split '\|', 6
            $record = $parts[0]
            switch ($record) {
                'PCT' {
                    Complete-PendingResume
                    $pct = 0; [void][int]::TryParse($parts[1], [ref]$pct)
                    $pct = [Math]::Max(0, [Math]::Min(100, $pct))
                    # Overall progress is monotonic for the lifetime of this splash.
                    if ($pct -gt $script:targetOverall) { $script:targetOverall = [double]$pct }
                    $stageMsg = if ($parts.Count -gt 2 -and $parts[2]) { $parts[2] } else { 'Working on setup' }
                    $stageText.Text = $stageMsg
                    $stageText.Foreground = $textBrush
                    $overallBar.Foreground = $progressBrush
                    $statusTag.Text = 'INSTALLING'
                    $detailText.Text = 'Preparing required components'
                    $bytesText.Text = ''
                    $footText.Text = Get-IdleFootText
                }
                'DL' {
                    Complete-PendingResume
                    $pct = 0; [void][int]::TryParse($parts[1], [ref]$pct)
                    $itemPct = -1; [void][int]::TryParse($parts[2], [ref]$itemPct)
                    $received = 0L; [void][long]::TryParse($parts[3], [ref]$received)
                    $total = 0L; [void][long]::TryParse($parts[4], [ref]$total)
                    $pct = [Math]::Max(0, [Math]::Min(100, $pct))
                    if ($pct -gt $script:targetOverall) { $script:targetOverall = [double]$pct }
                    $name = if ($parts.Count -gt 5 -and $parts[5]) { $parts[5] } else { 'Working on setup' }
                    $stageText.Foreground = $textBrush
                    $overallBar.Foreground = $progressBrush
                    $statusTag.Text = 'INSTALLING'
                    $clampedItem = [Math]::Max(0, [Math]::Min(100, $itemPct))
                    if ($itemPct -ge 0) {
                        if ($clampedItem -ge 100) {
                            $detailText.Text = $name + '  [complete]'
                        } else {
                            $detailText.Text = ('{0}  [{1}%]' -f $name, $clampedItem)
                        }
                    } else {
                        $detailText.Text = $name
                    }
                    if ($total -gt 0) {
                        $bytesText.Text = ('{0:N1} MB of {1:N1} MB' -f ($received / 1MB), ($total / 1MB))
                    } elseif ($received -gt 0) {
                        $bytesText.Text = ('{0:N1} MB transferred' -f ($received / 1MB))
                    } elseif ($itemPct -ge 100) {
                        $bytesText.Text = 'Completed'
                    } elseif ($itemPct -ge 97) {
                        $bytesText.Text = 'Finalizing'
                    } else {
                        $bytesText.Text = ''
                    }
                    $footText.Text = Get-IdleFootText
                }
                'PAUSED' {
                    if ($script:controlPending -ne 'RESUME') {
                        $script:paused = $true
                        $script:controlPending = ''
                        $script:controlRequestedAt = $null
                        $pauseButton.Content = 'Resume'
                        $pauseButton.IsEnabled = $true
                        $overallBar.Foreground = $errorBrush
                        $statusTag.Text = 'PAUSED'
                        $footText.Text = 'Setup paused. Choose Resume to continue.'
                    }
                }
                'CONTROL_ERROR' {
                    $script:paused = $false
                    $script:controlPending = ''
                    $script:controlRequestedAt = $null
                    $pauseButton.Content = 'Pause'
                    $pauseButton.IsEnabled = $true
                    $overallBar.Foreground = $progressBrush
                    $statusTag.Text = 'INSTALLING'
                    $detailText.Text = if ($parts.Count -gt 1 -and $parts[1]) { $parts[1] } else { 'Pause request could not be applied' }
                    $footText.Text = 'Setup is still running. You can try Pause again.'
                }
                'FAILED' {
                    $script:isFailedOrCancelled = $true
                    $script:paused = $false
                    $script:controlPending = ''
                    $script:controlRequestedAt = $null
                    # New workers publish FAILED|TS-xxxx|message; legacy files only carry FAILED|message.
                    $code = ''
                    $msg = ''
                    if ($parts.Count -ge 3 -and $parts[1] -match '^TS-[0-9]{4}$') {
                        $code = $parts[1]
                        $msg = (@($parts[2..($parts.Count - 1)]) -join '|')
                    } elseif ($parts.Count -gt 1 -and $parts[1]) {
                        $msg = (@($parts[1..($parts.Count - 1)]) -join '|')
                    }
                    if (-not $msg) { $msg = 'Setup failed' }
                    $stageText.Text = if ($code) { $code + ' - ' + $msg } else { $msg }
                    $stageText.Foreground = $errorTextBrush
                    $detailText.Text = if ($code) { 'Setup stopped (' + $code + ')' } else { 'Setup stopped' }
                    $bytesText.Text = ''
                    $footText.Text = 'Opening the TurboSparx error screen...'
                    $overallBar.Foreground = $errorBrush
                    $statusTag.Text = 'FAILED'
                    $pauseButton.IsEnabled = $false
                    Set-CloseAction
                    $script:failedSince = [DateTime]::UtcNow
                }
                'CANCELLED' {
                    $script:isFailedOrCancelled = $true
                    $script:paused = $false
                    $script:controlPending = ''
                    $script:controlRequestedAt = $null
                    $stageText.Text = if ($parts.Count -gt 1 -and $parts[1]) { $parts[1] } else { 'Setup cancelled' }
                    $stageText.Foreground = $errorTextBrush
                    $overallBar.Foreground = $errorBrush
                    $statusTag.Text = 'CANCELLED'
                    $detailText.Text = 'The setup worker has stopped'
                    $bytesText.Text = ''
                    $footText.Text = 'Close this window when ready.'
                    $pauseButton.IsEnabled = $false
                    Set-CloseAction
                }
                'READY' {
                    if (-not $script:isReady) {
                        $script:isReady = $true
                        $script:paused = $false
                        $script:targetOverall = 100.0
                        $stageText.Text = 'TurboSparx is ready'
                        $stageText.Foreground = $textBrush
                        $detailText.Text = 'All components installed'
                        $bytesText.Text = 'Setup complete'
                        $footText.Text = 'Launching TurboSparx.'
                        $overallBar.Foreground = $successBrush
                        $statusTag.Text = 'READY'
                        $pauseButton.IsEnabled = $false
                        $cancelButton.IsEnabled = $false
                        $script:readySince = [DateTime]::UtcNow
                        $script:closingByReady = $true
                    }
                }
            }
        }
    }

    # Smooth, monotonic interpolation for the single overall progress bar.
    $diffOverall = $script:targetOverall - $script:displayOverall
    if ([Math]::Abs($diffOverall) -lt 0.15) {
        $script:displayOverall = $script:targetOverall
    } else {
        $script:displayOverall += $diffOverall * 0.20
    }
    $overallValue = [Math]::Max(0.0, [Math]::Min(100.0, $script:displayOverall))
    $overallBar.Value = $overallValue
    $overallLabel.Text = ('{0}%' -f [int][Math]::Round($overallValue))

    if ($script:cancelRequested -and $script:cancelSince -and -not $script:isFailedOrCancelled) {
        $status = ''
        try { if ([System.IO.File]::Exists($StatusFile)) { $status = [System.IO.File]::ReadAllText($StatusFile).Trim() } } catch { }
        if ($status.StartsWith('CANCELLED')) {
            $script:isFailedOrCancelled = $true
            $script:controlPending = ''
            $script:controlRequestedAt = $null
            Set-CloseAction
            $pauseButton.IsEnabled = $false
            $stageText.Text = 'Setup cancelled'
            $stageText.Foreground = $errorTextBrush
            $overallBar.Foreground = $errorBrush
            $statusTag.Text = 'CANCELLED'
            $detailText.Text = 'The setup worker has stopped'
            $bytesText.Text = ''
            $footText.Text = 'Close this window when ready.'
        } elseif (([DateTime]::UtcNow - $script:cancelSince).TotalSeconds -gt 9) {
            Stop-WorkerTree
            $script:isFailedOrCancelled = $true
            $script:controlPending = ''
            $script:controlRequestedAt = $null
            Set-CloseAction
            $pauseButton.IsEnabled = $false
            $stageText.Text = 'Setup stopped'
            $stageText.Foreground = $errorTextBrush
            $overallBar.Foreground = $errorBrush
            $statusTag.Text = 'CANCELLED'
            $detailText.Text = 'Process tree force-stopped'
            $bytesText.Text = ''
            $footText.Text = 'The worker did not acknowledge the cancel request.'
            try { [System.IO.File]::WriteAllText($StatusFile, 'CANCELLED|Setup force-stopped by user', [System.Text.Encoding]::UTF8) } catch { }
        }
    }
    if ($script:controlPending -and $script:controlRequestedAt -and -not $script:cancelRequested) {
        $pendingSeconds = ([DateTime]::UtcNow - $script:controlRequestedAt).TotalSeconds
        if ($script:controlPending -eq 'PAUSE' -and $pendingSeconds -gt 25) {
            [void](Write-Control 'RESUME')
            $script:controlPending = ''
            $script:controlRequestedAt = $null
            $script:paused = $false
            $pauseButton.Content = 'Pause'
            $pauseButton.IsEnabled = $true
            $overallBar.Foreground = $progressBrush
            $statusTag.Text = 'INSTALLING'
            $detailText.Text = 'Pause was not confirmed'
            $footText.Text = 'Setup is still running. You can try Pause again.'
        } elseif ($script:controlPending -eq 'RESUME' -and $pendingSeconds -gt 25) {
            $script:controlPending = ''
            $script:controlRequestedAt = $null
            $script:paused = $true
            $pauseButton.Content = 'Resume'
            $pauseButton.IsEnabled = $true
            $overallBar.Foreground = $errorBrush
            $statusTag.Text = 'PAUSED'
            $detailText.Text = 'Resume is taking longer than expected'
            $footText.Text = 'The worker will keep retrying. Choose Resume to retry if needed.'
        }
    }
    if ($script:readySince -and ([DateTime]::UtcNow - $script:readySince).TotalSeconds -gt 1.25) {
        $timer.Stop(); $window.Close()
    }
    # On failure, get the splash out of the way quickly so the error screen is visible.
    if ($script:failedSince -and ([DateTime]::UtcNow - $script:failedSince).TotalSeconds -gt 0.55) {
        $timer.Stop(); $window.Close()
    }
})

$window.Add_MouseLeftButtonDown({
    param($sender, $e)
    if ($e.ButtonState -eq [System.Windows.Input.MouseButtonState]::Pressed) {
        try { $window.DragMove() } catch { }
    }
})

$pauseButton.Add_Click({
    if ($script:cancelRequested -or $script:isFailedOrCancelled -or $script:isReady -or $script:controlPending) { return }
    $command = if ($script:paused) { 'RESUME' } else { 'PAUSE' }
    if (-not (Write-Control $command)) {
        $statusTag.Text = if ($script:paused) { 'PAUSED' } else { 'INSTALLING' }
        $detailText.Text = 'Could not write the setup control file'
        $footText.Text = 'Check that the runtime folder is writable.'
        return
    }
    $script:controlPending = $command
    $script:controlRequestedAt = [DateTime]::UtcNow
    $pauseButton.IsEnabled = $false
    if ($command -eq 'RESUME') {
        $pauseButton.Content = 'Resuming...'
        $statusTag.Text = 'RESUMING'
        $footText.Text = 'Waiting for the setup worker to resume.'
    } else {
        $pauseButton.Content = 'Pausing...'
        $statusTag.Text = 'PAUSING'
        $footText.Text = 'Waiting for the setup worker to pause safely.'
    }
})

$cancelButton.Add_Click({
    if ($script:isFailedOrCancelled -or $script:closingByReady) { $timer.Stop(); $window.Close(); return }
    if ($script:cancelRequested) { return }
    $script:cancelRequested = $true
    $script:cancelSince = [DateTime]::UtcNow
    $cancelButton.Content = 'Cancelling...'
    $cancelButton.IsEnabled = $false
    $pauseButton.IsEnabled = $false
    $stageText.Text = 'Requesting cancellation'
    $stageText.Foreground = $textBrush
    $statusTag.Text = 'CANCELLING'
    $detailText.Text = 'Stopping the active setup task safely'
    $bytesText.Text = ''
    $footText.Text = 'Waiting for the setup worker to stop.'
    if (-not (Write-Control 'CANCEL')) {
        $footText.Text = 'Control file unavailable; stopping the setup process tree.'
        Stop-WorkerTree
    }
})

$window.Add_Closing({
    if (-not $script:closingByReady -and -not $script:cancelRequested -and -not $script:isFailedOrCancelled) {
        $script:cancelRequested = $true
        $script:cancelSince = [DateTime]::UtcNow
        Write-Control 'CANCEL'
        $timer.Stop()
        Stop-WorkerTree
    }
})
$window.Add_Loaded({
    Initialize-AsciiArt
    Update-AsciiArt
    $timer.Start()
})
[void]$window.ShowDialog()
