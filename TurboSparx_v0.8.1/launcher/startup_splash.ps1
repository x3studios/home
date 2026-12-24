[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$StatusFile,
    [Parameter(Mandatory=$true)][string]$ControlFile,
    [Parameter(Mandatory=$true)][string]$RootPath
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationFramework,PresentationCore,WindowsBase,System.Xaml

# X3 Carbon palette:
#   bg #070708 | surface #0b0b0d | elevated #101013 | hover #141418
#   border #1e1e22 | border-strong #2e2e34
#   text #f4f4f5 | secondary #a1a1aa | muted #71717a
#   cyan #22d3ee | blue #60a5fa | green #4ade80 | red #f87171
[xml]$xaml = @'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="TurboSparx Setup" Width="624" Height="388" WindowStartupLocation="CenterScreen"
        ResizeMode="NoResize" WindowStyle="None" AllowsTransparency="True" Background="Transparent"
        ShowInTaskbar="True" FontFamily="Segoe UI Variable Text, Segoe UI" UseLayoutRounding="True"
        TextOptions.TextFormattingMode="Display">
  <Window.Resources>
    <SolidColorBrush x:Key="PrimaryBrush" Color="#22D3EE"/>
    <SolidColorBrush x:Key="OverallBrush" Color="#FAFAFA"/>
    <SolidColorBrush x:Key="ItemBrush" Color="#4ADE80"/>
    <SolidColorBrush x:Key="SuccessBrush" Color="#4ADE80"/>
    <SolidColorBrush x:Key="ErrorBrush" Color="#F87171"/>
    <!-- The overall installer progress stays neutral; actual downloads are segmented in FileRail below. -->
    <SolidColorBrush x:Key="NeutralTrackBrush" Color="#1E1E22"/>

    <DrawingBrush x:Key="DotGridBrush" TileMode="Tile" Viewport="0,0,24,24" ViewportUnits="Absolute"
                  Viewbox="0,0,24,24" ViewboxUnits="Absolute">
      <DrawingBrush.Drawing>
        <GeometryDrawing Brush="#19191D">
          <GeometryDrawing.Geometry>
            <EllipseGeometry Center="2,2" RadiusX="1" RadiusY="1"/>
          </GeometryDrawing.Geometry>
        </GeometryDrawing>
      </DrawingBrush.Drawing>
    </DrawingBrush>

    <Style x:Key="TsProgressStyle" TargetType="{x:Type ProgressBar}">
      <Setter Property="Height" Value="10"/>
      <Setter Property="Background" Value="{StaticResource NeutralTrackBrush}"/>
      <Setter Property="Foreground" Value="{StaticResource PrimaryBrush}"/>
      <Setter Property="BorderThickness" Value="0"/>
      <Setter Property="IsIndeterminate" Value="False"/>
      <Setter Property="SnapsToDevicePixels" Value="True"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="{x:Type ProgressBar}">
            <Grid x:Name="PART_Track" Background="Transparent" ClipToBounds="True">
              <Border x:Name="TrackFill" CornerRadius="0" Background="{TemplateBinding Background}"
                      BorderBrush="#1E1E22" BorderThickness="1"/>
              <Border x:Name="PART_Indicator" CornerRadius="0" Margin="0" HorizontalAlignment="Left"
                      Background="{TemplateBinding Foreground}"/>
            </Grid>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>

    <Style x:Key="TsButton" TargetType="{x:Type Button}">
      <Setter Property="Height" Value="36"/>
      <Setter Property="MinWidth" Value="88"/>
      <Setter Property="Padding" Value="16,0"/>
      <Setter Property="FontSize" Value="12.5"/>
      <Setter Property="FontWeight" Value="Medium"/>
      <Setter Property="Foreground" Value="#F4F4F5"/>
      <Setter Property="Background" Value="#0B0B0D"/>
      <Setter Property="BorderBrush" Value="#2E2E34"/>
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
                <Setter TargetName="BtnBorder" Property="Background" Value="#141418"/>
                <Setter TargetName="BtnBorder" Property="BorderBrush" Value="#52525B"/>
              </Trigger>
              <Trigger Property="IsPressed" Value="True">
                <Setter TargetName="BtnBorder" Property="Background" Value="#101013"/>
                <Setter TargetName="BtnBorder" Property="BorderBrush" Value="#3A3A42"/>
              </Trigger>
              <Trigger Property="IsEnabled" Value="False">
                <Setter TargetName="BtnBorder" Property="Opacity" Value="0.45"/>
              </Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>

    <Style x:Key="TsAccentButton" TargetType="{x:Type Button}" BasedOn="{StaticResource TsButton}">
      <Setter Property="Foreground" Value="#09090B"/>
      <Setter Property="Background" Value="#FAFAFA"/>
      <Setter Property="BorderBrush" Value="#FAFAFA"/>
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
                <Setter TargetName="BtnBorder" Property="Background" Value="#E4E4E7"/>
                <Setter TargetName="BtnBorder" Property="BorderBrush" Value="#E4E4E7"/>
              </Trigger>
              <Trigger Property="IsPressed" Value="True">
                <Setter TargetName="BtnBorder" Property="Background" Value="#D4D4D8"/>
                <Setter TargetName="BtnBorder" Property="BorderBrush" Value="#D4D4D8"/>
              </Trigger>
              <Trigger Property="IsEnabled" Value="False">
                <Setter TargetName="BtnBorder" Property="Opacity" Value="0.42"/>
              </Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>

    <Style x:Key="TsDangerButton" TargetType="{x:Type Button}" BasedOn="{StaticResource TsButton}">
      <Setter Property="Foreground" Value="#F87171"/>
      <Setter Property="Background" Value="#120C0D"/>
      <Setter Property="BorderBrush" Value="#52F87171"/>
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
                <Setter TargetName="BtnBorder" Property="Background" Value="#1E1214"/>
                <Setter TargetName="BtnBorder" Property="BorderBrush" Value="#94F87171"/>
              </Trigger>
              <Trigger Property="IsPressed" Value="True">
                <Setter TargetName="BtnBorder" Property="Background" Value="#281619"/>
                <Setter TargetName="BtnBorder" Property="BorderBrush" Value="#CCF87171"/>
              </Trigger>
              <Trigger Property="IsEnabled" Value="False">
                <Setter TargetName="BtnBorder" Property="Opacity" Value="0.42"/>
              </Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>
  </Window.Resources>

  <Grid>
    <Border Margin="14" CornerRadius="0" Background="#070708" BorderBrush="#1E1E22" BorderThickness="1">
      <Border.Effect>
        <DropShadowEffect BlurRadius="34" ShadowDepth="10" Direction="270" Opacity="0.62" Color="#000000"/>
      </Border.Effect>
      <Grid>
        <Border Background="{StaticResource DotGridBrush}" IsHitTestVisible="False"/>
        <Grid Margin="28,26,28,24">
        <Grid.RowDefinitions>
          <RowDefinition Height="Auto"/>
          <RowDefinition Height="22"/>
          <RowDefinition Height="Auto"/>
          <RowDefinition Height="14"/>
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
            <ColumnDefinition Width="Auto"/>
          </Grid.ColumnDefinitions>
          <Border x:Name="BrandTile" Width="60" Height="60" CornerRadius="0" Background="#101013" BorderBrush="#2E2E34" BorderThickness="1" Margin="0,0,16,0" ClipToBounds="True">
            <Grid>
              <Image x:Name="BrandImage" Stretch="UniformToFill" Visibility="Collapsed"/>
              <TextBlock x:Name="BrandFallback" Text="✦" Foreground="#22D3EE" FontSize="28" FontWeight="SemiBold"
                         HorizontalAlignment="Center" VerticalAlignment="Center" Margin="0,-2,0,0"/>
            </Grid>
          </Border>
          <StackPanel Grid.Column="1" VerticalAlignment="Center">
            <TextBlock Text="STUDY WORKSPACE" Foreground="#71717A" FontSize="9.5" FontWeight="Medium"
                       FontFamily="Cascadia Mono, Consolas" Margin="0,0,0,5"/>
            <TextBlock Text="TurboSparx" Foreground="#F4F4F5" FontSize="21" FontWeight="SemiBold"/>
            <TextBlock Text="Preparing your study workspace" Foreground="#A1A1AA" FontSize="11.5" Margin="0,3,0,0"/>
          </StackPanel>
          <TextBlock Grid.Column="2" Text="X3 // INSTALLER" Foreground="#71717A" FontSize="9"
                     FontFamily="Cascadia Mono, Consolas" VerticalAlignment="Top" Margin="0,4,0,0"/>
        </Grid>

        <StackPanel Grid.Row="2">
          <TextBlock x:Name="StageText" Text="Starting the setup engine" Foreground="#F4F4F5" FontSize="14"
                     FontWeight="SemiBold" TextTrimming="CharacterEllipsis" Margin="0,0,0,10"/>
          <Grid>
            <Grid.ColumnDefinitions>
              <ColumnDefinition Width="*"/>
              <ColumnDefinition Width="Auto"/>
            </Grid.ColumnDefinitions>
            <ProgressBar x:Name="OverallBar" Style="{StaticResource TsProgressStyle}" Height="10"
                         Foreground="{StaticResource OverallBrush}"
                         Minimum="0" Maximum="100" Value="0" VerticalAlignment="Center"/>
            <TextBlock x:Name="OverallLabel" Grid.Column="1" Text="0%" Foreground="#F4F4F5" FontSize="12"
                       FontWeight="Medium" FontFamily="Cascadia Mono, Consolas" MinWidth="44"
                       TextAlignment="Right" Margin="14,0,0,0" VerticalAlignment="Center"/>
          </Grid>
        </StackPanel>

        <Border x:Name="FilePanel" Grid.Row="4" CornerRadius="0" Background="#0B0B0D" BorderBrush="#1E1E22"
                BorderThickness="1" Padding="14,12,14,12" Visibility="Collapsed">
          <StackPanel>
            <Grid Margin="0,0,0,9">
              <Grid.ColumnDefinitions>
                <ColumnDefinition Width="*"/>
                <ColumnDefinition Width="Auto"/>
              </Grid.ColumnDefinitions>
              <TextBlock x:Name="FileLabel" Text="Current step" Foreground="#F4F4F5" FontSize="12"
                         TextTrimming="CharacterEllipsis" VerticalAlignment="Center"/>
              <TextBlock x:Name="FilePercent" Grid.Column="1" Text="0%" Foreground="#4ADE80" FontSize="12"
                         FontWeight="Medium" FontFamily="Cascadia Mono, Consolas" MinWidth="44"
                         TextAlignment="Right" Margin="12,0,0,0" VerticalAlignment="Center"/>
            </Grid>
            <TextBlock x:Name="BytesLabel" Text="" Foreground="#71717A" FontSize="10" FontFamily="Cascadia Mono, Consolas" Margin="0,0,0,8"
                       TextTrimming="CharacterEllipsis" Height="15"/>
            <Grid Height="6" ClipToBounds="True">
              <ProgressBar x:Name="FileBar" Style="{StaticResource TsProgressStyle}" Height="6" Visibility="Collapsed"
                           Foreground="{StaticResource ItemBrush}" Minimum="0" Maximum="100" Value="0"/>
              <Border x:Name="FileRail" Height="6" CornerRadius="0" Background="#141418"
                      BorderBrush="#1E1E22" BorderThickness="1" ClipToBounds="True">
                <Canvas x:Name="FileSegmentsCanvas" ClipToBounds="True"/>
              </Border>
            </Grid>
          </StackPanel>
        </Border>

        <Grid Grid.Row="8">
          <Grid.ColumnDefinitions>
            <ColumnDefinition Width="*"/>
            <ColumnDefinition Width="Auto"/>
          </Grid.ColumnDefinitions>
          <TextBlock x:Name="FootText" Text="You can pause or cancel setup at any time." Foreground="#71717A"
                     FontSize="10.5" VerticalAlignment="Center" TextTrimming="CharacterEllipsis" Margin="0,0,12,0"/>
          <StackPanel Grid.Column="1" Orientation="Horizontal">
            <Button x:Name="PauseButton" Content="Pause" Style="{StaticResource TsAccentButton}" Margin="0,0,8,0"/>
            <Button x:Name="CancelButton" Content="Cancel" Style="{StaticResource TsDangerButton}"/>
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
$stageText = $window.FindName('StageText')
$overallBar = $window.FindName('OverallBar')
$overallLabel = $window.FindName('OverallLabel')
$filePanel = $window.FindName('FilePanel')
$fileLabel = $window.FindName('FileLabel')
$filePercent = $window.FindName('FilePercent')
$fileBar = $window.FindName('FileBar')
$fileRail = $window.FindName('FileRail')
$fileSegmentsCanvas = $window.FindName('FileSegmentsCanvas')
$bytesLabel = $window.FindName('BytesLabel')
$footText = $window.FindName('FootText')
$pauseButton = $window.FindName('PauseButton')
$cancelButton = $window.FindName('CancelButton')

$primaryBrush = $window.Resources['PrimaryBrush']
$successBrush = $window.Resources['SuccessBrush']
$errorBrush = $window.Resources['ErrorBrush']
$textBrush = (New-Object System.Windows.Media.BrushConverter).ConvertFromString('#F4F4F5')
$mutedBrush = (New-Object System.Windows.Media.BrushConverter).ConvertFromString('#A1A1AA')
$primaryTextBrush = (New-Object System.Windows.Media.BrushConverter).ConvertFromString('#22D3EE')
$errorTextBrush = (New-Object System.Windows.Media.BrushConverter).ConvertFromString('#F87171')
$warningTextBrush = (New-Object System.Windows.Media.BrushConverter).ConvertFromString('#22D3EE')
$brushConverter = New-Object System.Windows.Media.BrushConverter

function Get-DownloadPartInfo([string]$Name) {
    $lower = ([string]$Name).ToLowerInvariant()
    if ($lower -match 'python') { return [pscustomobject]@{ Key='python'; Label='Python'; Accent='#22D3EE'; Panel='#0A1416'; Border='#4022D3EE'; Weight=30000000.0 } }
    if ($lower -match 'google.?genai|genai') { return [pscustomobject]@{ Key='genai'; Label='Google GenAI'; Accent='#60A5FA'; Panel='#0C131E'; Border='#4060A5FA'; Weight=8000000.0 } }
    if ($lower -match 'playwright') { return [pscustomobject]@{ Key='playwright'; Label='Playwright'; Accent='#818CF8'; Panel='#0F1020'; Border='#40818CF8'; Weight=12000000.0 } }
    if ($lower -match 'keyboard') { return [pscustomobject]@{ Key='keyboard'; Label='Keyboard shortcuts'; Accent='#FBBF24'; Panel='#17130A'; Border='#40FBBF24'; Weight=1000000.0 } }
    if ($lower -match 'brave') { return [pscustomobject]@{ Key='brave'; Label='Brave'; Accent='#FB923C'; Panel='#1A120B'; Border='#40FB923C'; Weight=18000000.0 } }
    if ($lower -match 'firefox') { return [pscustomobject]@{ Key='firefox'; Label='Firefox'; Accent='#F472B6'; Panel='#1A0F16'; Border='#40F472B6'; Weight=80000000.0 } }
    if ($lower -match 'chromium') { return [pscustomobject]@{ Key='chromium'; Label='Chromium'; Accent='#2DD4BF'; Panel='#0A1614'; Border='#402DD4BF'; Weight=150000000.0 } }
    if ($lower -match 'edge|msedge') { return [pscustomobject]@{ Key='edge'; Label='Microsoft Edge'; Accent='#38BDF8'; Panel='#0B141B'; Border='#4038BDF8'; Weight=120000000.0 } }
    if ($lower -match 'chrome') { return [pscustomobject]@{ Key='chrome'; Label='Google Chrome'; Accent='#4ADE80'; Panel='#0B1710'; Border='#404ADE80'; Weight=120000000.0 } }
    if ($lower -match 'pip|get-pip') { return [pscustomobject]@{ Key='pip'; Label='pip'; Accent='#4ADE80'; Panel='#0B1710'; Border='#404ADE80'; Weight=3000000.0 } }
    if ($lower -match 'download|collecting|using cached|transfer') { return [pscustomobject]@{ Key='misc'; Label='Other download'; Accent='#A1A1AA'; Panel='#111114'; Border='#40A1A1AA'; Weight=5000000.0 } }
    return $null
}

function Set-CurrentItemAccent([string]$Name) {
    $partInfo = Get-DownloadPartInfo $Name
    if (-not $partInfo -and $script:pendingPartHint) { $partInfo = Get-DownloadPartInfo $script:pendingPartHint }
    if (-not $partInfo) { return }
    $itemBrush = $brushConverter.ConvertFromString($partInfo.Accent)
    $fileBar.Foreground = $itemBrush
    $filePercent.Foreground = $itemBrush
    $filePanel.Background = $brushConverter.ConvertFromString($partInfo.Panel)
    $filePanel.BorderBrush = $brushConverter.ConvertFromString($partInfo.Border)
}

function Find-DownloadPart([string]$Key) {
    foreach ($part in $script:downloadParts) { if ($part.Key -eq $Key) { return $part } }
    return $null
}

function Complete-CurrentDownloadPart {
    if (-not $script:currentPartKey) { return }
    $part = Find-DownloadPart $script:currentPartKey
    if ($part) { $part.Progress = 100.0; $part.Complete = $true }
    $script:currentPartKey = ''
}

function Register-DownloadPart([string]$Name, [int]$Percent, [long]$TotalBytes) {
    $info = Get-DownloadPartInfo $Name
    if (-not $info -and $script:pendingPartHint) { $info = Get-DownloadPartInfo $script:pendingPartHint }
    if (-not $info) { return }
    if ($script:currentPartKey -and $script:currentPartKey -ne $info.Key) { Complete-CurrentDownloadPart }
    $part = Find-DownloadPart $info.Key
    if (-not $part) {
        $part = [pscustomobject]@{ Key=$info.Key; Label=$info.Label; Accent=$info.Accent; Weight=[double]$info.Weight; Progress=0.0; Complete=$false }
        [void]$script:downloadParts.Add($part)
    } elseif ($part.Complete -and $script:currentPartKey -ne $info.Key) {
        $part.Progress = 0.0
        $part.Complete = $false
    }
    if ($TotalBytes -gt 0) { $part.Weight = [Math]::Max([double]$part.Weight,[double]$TotalBytes) }
    if (-not $part.Complete -and $Percent -ge 0) { $part.Progress = [Math]::Max([double]$part.Progress,[double][Math]::Min(100,$Percent)) }
    if ($Percent -ge 100) { $part.Progress=100.0; $part.Complete=$true }
    $script:currentPartKey = $info.Key
}

function Update-DownloadSegments {
    if (-not $fileSegmentsCanvas -or -not $fileRail) { return }
    $width = [Math]::Max(0.0, [double]$fileRail.ActualWidth - 2.0)
    $height = [Math]::Max(1.0, [double]$fileRail.ActualHeight - 2.0)
    $fileSegmentsCanvas.Width = $width
    $fileSegmentsCanvas.Height = $height
    $fileSegmentsCanvas.Children.Clear()
    $parts = @($script:downloadParts.ToArray())
    if ($parts.Count -eq 0 -or $width -le 0) { return }
    $gap = 2.0
    $usable = [Math]::Max(0.0, $width - ($gap * ($parts.Count - 1)))
    $weightTotal = 0.0
    foreach ($part in $parts) { $weightTotal += [Math]::Max(1.0,[double]$part.Weight) }
    if ($weightTotal -le 0) { return }
    $x = 0.0
    foreach ($part in $parts) {
        $segmentWidth = $usable * ([double]$part.Weight / $weightTotal)
        $slot = New-Object System.Windows.Shapes.Rectangle
        $slot.Width = $segmentWidth; $slot.Height = $height
        $slot.Fill = $brushConverter.ConvertFromString('#1E1E22')
        $slot.ToolTip = $part.Label + ' download part'
        [System.Windows.Controls.Canvas]::SetLeft($slot,$x)
        [System.Windows.Controls.Canvas]::SetTop($slot,0.0)
        [void]$fileSegmentsCanvas.Children.Add($slot)
        $pct = [double]$part.Progress
        if (-not $part.Complete -and $part.Key -eq $script:currentPartKey) { $pct = [Math]::Max($pct,[double]$script:displayFile) }
        $fillWidth = $segmentWidth * ([Math]::Max(0.0,[Math]::Min(100.0,$pct)) / 100.0)
        if ($fillWidth -gt 0.5) {
            $fill = New-Object System.Windows.Shapes.Rectangle
            $fill.Width = $fillWidth; $fill.Height = $height
            $fill.Fill = $brushConverter.ConvertFromString($part.Accent)
            $fill.ToolTip = $part.Label + ' ' + [int][Math]::Round($pct) + '%'
            [System.Windows.Controls.Canvas]::SetLeft($fill,$x)
            [System.Windows.Controls.Canvas]::SetTop($fill,0.0)
            [void]$fileSegmentsCanvas.Children.Add($fill)
        }
        $x += $segmentWidth + $gap
    }
}

$timer = New-Object Windows.Threading.DispatcherTimer
$timer.Interval = [TimeSpan]::FromMilliseconds(45)
$script:closingByReady = $false
$script:cancelRequested = $false
$script:paused = $false
$script:cancelSince = $null
$script:readySince = $null
$script:targetOverall = 0.0
$script:displayOverall = 0.0
$script:targetFile = 0.0
$script:displayFile = 0.0
$script:lastStatusRead = [DateTime]::MinValue
$script:lastItemName = ''
$script:isFailedOrCancelled = $false
$script:isReady = $false
$script:controlPending = ''
$script:controlRequestedAt = $null
$script:downloadParts = New-Object 'System.Collections.Generic.List[object]'
$script:currentPartKey = ''
$script:pendingPartHint = ''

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

function Reset-CurrentItem([string]$Name, [int]$ItemPercent) {
    $script:lastItemName = $Name
    if ($ItemPercent -ge 0) {
        $clamped = [Math]::Max(0, [Math]::Min(100, $ItemPercent))
        $script:displayFile = 0.0
        $script:targetFile = [double]$clamped
    } else {
        $script:displayFile = 0.0
        $script:targetFile = 0.0
    }
}

$timer.Add_Tick({
    $now = [DateTime]::UtcNow

    # Poll the status file every ~180 ms while animating the bars every 45 ms.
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
                    if ($script:controlPending -eq 'RESUME') {
                        $script:controlPending = ''; $script:controlRequestedAt = $null
                        $script:paused = $false; $pauseButton.Content = 'Pause'; $pauseButton.IsEnabled = $true
                        $footText.Text = 'Setup resumed.'
                    }
                    $pct = 0; [void][int]::TryParse($parts[1], [ref]$pct)
                    $pct = [Math]::Max(0, [Math]::Min(100, $pct))
                    if ($pct -le 0) {
                        $script:targetOverall = 0.0
                        $script:displayOverall = 0.0
                    } elseif ($pct -gt $script:targetOverall) {
                        $script:targetOverall = [double]$pct
                    }
                    $stageMsg = if ($parts.Count -gt 2 -and $parts[2]) { $parts[2] } else { 'Working on setup' }
                    $stagePart = Get-DownloadPartInfo $stageMsg
                    if ($stagePart) {
                        if ($script:currentPartKey -and $script:currentPartKey -ne $stagePart.Key) { Complete-CurrentDownloadPart }
                        $script:pendingPartHint = $stagePart.Key
                    } else {
                        Complete-CurrentDownloadPart
                        $script:pendingPartHint = ''
                    }
                    $stageText.Text = $stageMsg
                    $stageText.Foreground = $textBrush
                    $overallBar.Foreground = $window.Resources['OverallBrush']
                    $fileLabel.Text = $stageMsg
                    if ($stageMsg -ne $script:lastItemName) {
                        Reset-CurrentItem $stageMsg -1
                        $bytesLabel.Text = ''
                    }
                    # The per-item download bar only appears while a real download reports item progress.
                    # Repeat launches that only run checks/installs keep a single overall bar.
                    $filePanel.Visibility = 'Collapsed'
                    $footText.Text = if ($script:controlPending -eq 'PAUSE') { 'Waiting for the setup worker to pause safely.' } elseif ($script:controlPending -eq 'RESUME') { 'Waiting for the setup worker to resume.' } elseif ($script:paused) { 'Setup paused.' } else { 'Preparing required components.' }
                }
                'DL' {
                    if ($script:controlPending -eq 'RESUME') {
                        $script:controlPending = ''; $script:controlRequestedAt = $null
                        $script:paused = $false; $pauseButton.Content = 'Pause'; $pauseButton.IsEnabled = $true
                        $footText.Text = 'Setup resumed.'
                    }
                    $pct = 0; [void][int]::TryParse($parts[1], [ref]$pct)
                    $itemPct = -1; [void][int]::TryParse($parts[2], [ref]$itemPct)
                    $received = 0L; [void][long]::TryParse($parts[3], [ref]$received)
                    $total = 0L; [void][long]::TryParse($parts[4], [ref]$total)
                    $pct = [Math]::Max(0, [Math]::Min(100, $pct))
                    $filePanel.Visibility = 'Visible'
                    if ($pct -gt $script:targetOverall) { $script:targetOverall = [double]$pct }
                    $name = if ($parts.Count -gt 5 -and $parts[5]) { $parts[5] } else { 'Working on setup' }
                    Register-DownloadPart $name $itemPct $total
                    Set-CurrentItemAccent $name
                    $stageText.Text = $name
                    $stageText.Foreground = $textBrush
                    $overallBar.Foreground = $window.Resources['OverallBrush']
                    $fileLabel.Text = $name
                    $clampedItem = [Math]::Max(0, [Math]::Min(100, $itemPct))
                    if ($name -ne $script:lastItemName) {
                        Reset-CurrentItem $name $(if ($itemPct -ge 0) { $clampedItem } else { -1 })
                    } elseif ($itemPct -ge 0 -and $clampedItem -gt $script:targetFile) {
                        $script:targetFile = [double]$clampedItem
                    }
                    if ($total -gt 0) {
                        $bytesLabel.Text = ('{0:N1} MB of {1:N1} MB' -f ($received / 1MB), ($total / 1MB))
                    } elseif ($received -gt 0) {
                        $bytesLabel.Text = ('{0:N1} MB transferred' -f ($received / 1MB))
                    } elseif ($itemPct -ge 100) {
                        $bytesLabel.Text = 'Completed'
                    } elseif ($itemPct -ge 97) {
                        $bytesLabel.Text = 'Finalizing'
                    } else {
                        $bytesLabel.Text = ''
                    }
                    $footText.Text = if ($script:controlPending -eq 'PAUSE') { 'Waiting for the setup worker to pause safely.' } elseif ($script:controlPending -eq 'RESUME') { 'Waiting for the setup worker to resume.' } elseif ($script:paused) { 'Setup paused.' } else { 'Preparing required components.' }
                }
                'PAUSED' {
                    if ($script:controlPending -ne 'RESUME') {
                        $script:paused = $true
                        $script:controlPending = ''; $script:controlRequestedAt = $null
                        $pauseButton.Content = 'Resume'; $pauseButton.IsEnabled = $true
                        $stageText.Text = if ($parts.Count -gt 1 -and $parts[1]) { $parts[1] } else { 'Setup paused' }
                        $stageText.Foreground = $primaryTextBrush
                        $overallBar.Foreground = $primaryBrush
                        $footText.Text = 'Setup paused. Choose Resume to continue.'
                    }
                }
                'CONTROL_ERROR' {
                    $script:paused = $false
                    $script:controlPending = ''; $script:controlRequestedAt = $null
                    $pauseButton.Content = 'Pause'; $pauseButton.IsEnabled = $true
                    $stageText.Text = if ($parts.Count -gt 1 -and $parts[1]) { $parts[1] } else { 'Pause request could not be applied' }
                    $stageText.Foreground = $warningTextBrush
                    $footText.Text = 'Setup is still running. You can try Pause again.'
                }
                'FAILED' {
                    $script:isFailedOrCancelled = $true
                    $script:paused = $false
                    $msg = if ($parts.Count -gt 1 -and $parts[1]) { $parts[1] } else { 'Setup failed' }
                    $stageText.Text = $msg
                    $stageText.Foreground = $errorTextBrush
                    $fileLabel.Text = 'Setup stopped'
                    $bytesLabel.Text = ''
                    $footText.Text = 'Check runtime\startup.log, then relaunch run.bat.'
                    $overallBar.Foreground = $errorBrush
                    $fileBar.Foreground = $errorBrush
                    $pauseButton.IsEnabled = $false
                    $cancelButton.Content = 'Close'
                    $cancelButton.IsEnabled = $true
                }
                'CANCELLED' {
                    $script:isFailedOrCancelled = $true
                    $script:paused = $false
                    $script:controlPending = ''; $script:controlRequestedAt = $null
                    $stageText.Text = if ($parts.Count -gt 1 -and $parts[1]) { $parts[1] } else { 'Setup cancelled' }
                    $stageText.Foreground = $errorTextBrush
                    $overallBar.Foreground = $errorBrush
                    $fileBar.Foreground = $errorBrush
                    $filePercent.Foreground = $errorTextBrush
                    $fileLabel.Text = 'Setup cancelled'
                    $bytesLabel.Text = ''
                    $footText.Text = 'The setup worker has stopped. Close this window when ready.'
                    $pauseButton.IsEnabled = $false
                    $cancelButton.Content = 'Close'
                    $cancelButton.IsEnabled = $true
                }
                'READY' {
                    if (-not $script:isReady) {
                        $script:isReady = $true
                        $script:paused = $false
                        $script:targetOverall = 100.0
                        $script:targetFile = 100.0
                        Complete-CurrentDownloadPart
                        foreach ($part in $script:downloadParts) { $part.Progress=100.0; $part.Complete=$true }
                        $script:pendingPartHint = ''
                        $stageText.Text = 'TurboSparx is ready'
                        $fileLabel.Text = 'Workspace opened'
                        $bytesLabel.Text = 'Setup complete'
                        $footText.Text = 'Launching TurboSparx.'
                        $filePanel.Visibility = 'Collapsed'
                        $overallBar.Foreground = $successBrush
                        $fileBar.Foreground = $successBrush
                        $filePercent.Foreground = $successBrush
                        $pauseButton.IsEnabled = $false
                        $cancelButton.IsEnabled = $false
                        $script:readySince = [DateTime]::UtcNow
                        $script:closingByReady = $true
                    }
                }
            }
        }
    }

    # Smooth, monotonic interpolation for the overall bar.
    $diffOverall = $script:targetOverall - $script:displayOverall
    if ([Math]::Abs($diffOverall) -lt 0.15) {
        $script:displayOverall = $script:targetOverall
    } else {
        $script:displayOverall += $diffOverall * 0.20
    }
    $overallValue = [Math]::Max(0.0, [Math]::Min(100.0, $script:displayOverall))
    $overallBar.Value = $overallValue
    $overallLabel.Text = ('{0}%' -f [int][Math]::Round($overallValue))

    # Current-step bar: always determinate and always shows a numeric percentage.
    $diffFile = $script:targetFile - $script:displayFile
    if ([Math]::Abs($diffFile) -lt 0.2) {
        $script:displayFile = $script:targetFile
    } else {
        $script:displayFile += $diffFile * 0.24
    }
    $fileValue = [Math]::Max(0.0, [Math]::Min(100.0, $script:displayFile))
    $fileBar.IsIndeterminate = $false
    $fileBar.Value = $fileValue
    $filePercent.Text = ('{0}%' -f [int][Math]::Round($fileValue))
    if ($script:currentPartKey) {
        $currentPart = Find-DownloadPart $script:currentPartKey
        if ($currentPart -and -not $currentPart.Complete) { $currentPart.Progress = [Math]::Max([double]$currentPart.Progress,[double]$fileValue) }
    }
    Update-DownloadSegments

    if ($script:cancelRequested -and $script:cancelSince -and -not $script:isFailedOrCancelled) {
        $status = ''
        try { if ([System.IO.File]::Exists($StatusFile)) { $status = [System.IO.File]::ReadAllText($StatusFile).Trim() } } catch { }
        if ($status.StartsWith('CANCELLED')) {
            $script:isFailedOrCancelled = $true
            $script:controlPending = ''; $script:controlRequestedAt = $null
            $cancelButton.Content = 'Close'
            $cancelButton.IsEnabled = $true
            $pauseButton.IsEnabled = $false
            $stageText.Text = 'Setup cancelled'
            $stageText.Foreground = $errorTextBrush
            $overallBar.Foreground = $errorBrush
            $fileBar.Foreground = $errorBrush
            $filePercent.Foreground = $errorTextBrush
            $footText.Text = 'Cancellation acknowledged. The setup worker has stopped.'
        } elseif (([DateTime]::UtcNow - $script:cancelSince).TotalSeconds -gt 9) {
            Stop-WorkerTree
            $script:isFailedOrCancelled = $true
            $script:controlPending = ''; $script:controlRequestedAt = $null
            $cancelButton.Content = 'Close'
            $cancelButton.IsEnabled = $true
            $pauseButton.IsEnabled = $false
            $stageText.Text = 'Setup stopped'
            $stageText.Foreground = $errorTextBrush
            $overallBar.Foreground = $errorBrush
            $fileBar.Foreground = $errorBrush
            $filePercent.Foreground = $errorTextBrush
            $footText.Text = 'The worker did not acknowledge; its process tree was force-stopped.'
            try { [System.IO.File]::WriteAllText($StatusFile, 'CANCELLED|Setup force-stopped by user', [System.Text.Encoding]::UTF8) } catch { }
        }
    }
    if ($script:controlPending -and $script:controlRequestedAt -and -not $script:cancelRequested) {
        $pendingSeconds = ([DateTime]::UtcNow - $script:controlRequestedAt).TotalSeconds
        if ($script:controlPending -eq 'PAUSE' -and $pendingSeconds -gt 25) {
            [void](Write-Control 'RESUME')
            $script:controlPending = ''; $script:controlRequestedAt = $null
            $script:paused = $false
            $pauseButton.Content = 'Pause'; $pauseButton.IsEnabled = $true
            $stageText.Text = 'Pause was not confirmed'
            $stageText.Foreground = $warningTextBrush
            $footText.Text = 'Setup is still running. You can try Pause again.'
        } elseif ($script:controlPending -eq 'RESUME' -and $pendingSeconds -gt 25) {
            $script:controlPending = ''; $script:controlRequestedAt = $null
            $script:paused = $true
            $pauseButton.Content = 'Resume'; $pauseButton.IsEnabled = $true
            $stageText.Text = 'Resume is taking longer than expected'
            $stageText.Foreground = $warningTextBrush
            $footText.Text = 'The worker will keep retrying. Choose Resume to retry if needed.'
        }
    }
    if ($script:readySince -and ([DateTime]::UtcNow - $script:readySince).TotalSeconds -gt 1.25) {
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
        $stageText.Text = 'Could not send the setup control request'
        $stageText.Foreground = $warningTextBrush
        $footText.Text = 'Check that the runtime folder is writable.'
        return
    }
    $script:controlPending = $command
    $script:controlRequestedAt = [DateTime]::UtcNow
    $pauseButton.IsEnabled = $false
    if ($command -eq 'RESUME') {
        $pauseButton.Content = 'Resuming...'
        $footText.Text = 'Waiting for the setup worker to resume.'
    } else {
        $pauseButton.Content = 'Pausing...'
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
    $stageText.Foreground = $errorTextBrush
    $footText.Text = 'Stopping the active setup task safely.'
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
$window.Add_Loaded({ $timer.Start() })
[void]$window.ShowDialog()
