{ ... }:
{
  programs.firefoxpwa = {
    enable = true;
    profiles."01J00000000000000000000000" = {
      name = "Web applications";
      sites = {
        "01J00000000000000000000001" = {
          name = "Microsoft Teams";
          url = "https://teams.microsoft.com/";
          desktopEntry.icon = ./icons/microsoft-teams.svg;
        };
        "01J00000000000000000000002" = {
          name = "Oxford Outlook";
          url = "https://outlook.office.com/mail/";
          desktopEntry.icon = ./icons/microsoft-outlook.svg;
        };
        "01J00000000000000000000003" = {
          name = "Oxford SharePoint";
          url = "https://oxforduniversity.sharepoint.com/";
          desktopEntry.icon = ./icons/microsoft-sharepoint.svg;
        };
        "01J00000000000000000000004" = {
          name = "ChatGPT";
          url = "https://chatgpt.com/";
          desktopEntry.icon = ./icons/chatgpt.svg;
        };
        "01J00000000000000000000005" = {
          name = "Oxford OneDrive";
          url = "https://www.microsoft365.com/launch/onedrive";
          desktopEntry.icon = ./icons/microsoft-onedrive.svg;
        };
        "01J00000000000000000000006" = {
          name = "BioRender";
          url = "https://app.biorender.com/user/signin";
          desktopEntry.icon = ./icons/biorender.svg;
          desktopEntry.categories = [ "Science" "Graphics" ];
        };
      };
    };
  };
}
