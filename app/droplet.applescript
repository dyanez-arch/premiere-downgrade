-- Premiere Downgrade: drop the newer project and a project saved in the
-- older Premiere onto this app (in either order). Double-click to pick files.

on run
	set newer to choose file with prompt "Choose the NEWER Premiere project (the one that won't open):" of type {"prproj", "com.adobe.premiere.project", "public.data"}
	set refFile to my askReference()
	my convert(newer, refFile)
end run

on open dropped
	set projects to {}
	repeat with f in dropped
		if (POSIX path of f) ends with ".prproj" then set end of projects to f
	end repeat
	if (count of projects) is 0 then
		display dialog "Drop .prproj files onto Premiere Downgrade." buttons {"OK"} default button 1 with icon caution
	else if (count of projects) is 1 then
		set refFile to my askReference()
		my convert(item 1 of projects, refFile)
	else if (count of projects) is 2 then
		my convert(item 1 of projects, item 2 of projects)
	else
		display dialog "Drop just two projects: the newer one and one saved in the older Premiere." buttons {"OK"} default button 1 with icon caution
	end if
end open

on askReference()
	return choose file with prompt "Now choose any project saved in the OLDER Premiere (a blank one is fine):" of type {"prproj", "com.adobe.premiere.project", "public.data"}
end askReference

on convert(a, b)
	set script_ to POSIX path of (path to resource "premiere_downgrade.py")
	set cmd to "for p in /opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3; do if [ -x \"$p\" ]; then exec \"$p\" " & quoted form of script_ & " " & quoted form of (POSIX path of a) & " " & quoted form of (POSIX path of b) & " 2>&1; fi; done; echo 'Error: Python 3 was not found on this Mac.'; exit 1"
	try
		set out to do shell script cmd
	on error errText
		display dialog errText buttons {"OK"} default button 1 with title "Premiere Downgrade" with icon stop
		return
	end try
	set savedPath to ""
	repeat with l in paragraphs of out
		if l starts with "Saved: " then set savedPath to text 8 thru -1 of l
	end repeat
	set choice to button returned of (display dialog out buttons {"OK", "Show in Finder"} default button 2 with title "Premiere Downgrade")
	if choice is "Show in Finder" and savedPath is not "" then
		do shell script "open -R " & quoted form of savedPath
	end if
end convert
