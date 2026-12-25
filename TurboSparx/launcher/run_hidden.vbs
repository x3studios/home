Option Explicit

Dim shell, fso, batchPath, commandLine, tempFolder, commandProcessor
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

If WScript.Arguments.Count < 1 Then
    WScript.Echo "TurboSparx launcher error: run.bat path was not supplied."
    WScript.Quit 2
End If

batchPath = CStr(WScript.Arguments(0))
If Not fso.FileExists(batchPath) Then
    WScript.Echo "TurboSparx launcher error: run.bat could not be found: " & batchPath
    WScript.Quit 2
End If

tempFolder = shell.ExpandEnvironmentStrings("%TEMP%")
If fso.FolderExists(tempFolder) Then shell.CurrentDirectory = tempFolder

Dim extraArgs, argIndex
extraArgs = ""
For argIndex = 1 To WScript.Arguments.Count - 1
    If LCase(CStr(WScript.Arguments(argIndex))) = "--scheduled" Then extraArgs = extraArgs & " --scheduled"
Next

commandProcessor = shell.ExpandEnvironmentStrings("%ComSpec%")
If commandProcessor = "%ComSpec%" Or Len(commandProcessor) = 0 Then commandProcessor = "cmd.exe"
' Explicitly quote both executable and batch path; avoid cmd /s's nested empty quotes.
commandLine = Chr(34) & commandProcessor & Chr(34) & " /d /c call " & Chr(34) & batchPath & Chr(34) & " --worker" & extraArgs
shell.Run commandLine, 0, False
