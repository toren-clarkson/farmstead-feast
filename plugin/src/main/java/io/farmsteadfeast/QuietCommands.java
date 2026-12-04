package io.farmsteadfeast;

import org.bukkit.Bukkit;
import org.bukkit.craftbukkit.CraftServer;

/** Automated functions must not broadcast command feedback to operators. */
final class QuietCommands {
    private static final net.minecraft.commands.CommandSource OUTPUT=new net.minecraft.commands.CommandSource(){
        public boolean acceptsSuccess(){return false;}
        public boolean acceptsFailure(){return true;}
        public boolean shouldInformAdmins(){return false;}
        public void sendSystemMessage(net.minecraft.network.chat.Component message){((CraftServer)Bukkit.getServer()).getServer().sendSystemMessage(message);}
        public org.bukkit.command.CommandSender getBukkitSender(net.minecraft.commands.CommandSourceStack stack){return ((CraftServer)Bukkit.getServer()).getServer().getBukkitSender(stack);}
    };
    static void run(String command){
        var server=((CraftServer)Bukkit.getServer()).getServer();
        server.getCommands().performPrefixedCommand(server.createCommandSourceStack().withSource(OUTPUT),command);
    }
}
