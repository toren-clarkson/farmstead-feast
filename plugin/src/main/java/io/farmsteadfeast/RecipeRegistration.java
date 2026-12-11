package io.farmsteadfeast;

import java.lang.reflect.*;
import java.util.*;
import net.minecraft.world.flag.FeatureFlagSet;
import net.minecraft.world.item.crafting.*;
import org.bukkit.*;
import org.bukkit.craftbukkit.CraftServer;
import org.bukkit.craftbukkit.util.CraftNamespacedKey;
import org.bukkit.inventory.Recipe;

/** Publish Bukkit recipes, native remainders and portable serving in one refresh. */
final class RecipeRegistration {
    private static final Field FLAGS;
    static {try{FLAGS=RecipeManager.class.getDeclaredField("enabledFlags");FLAGS.setAccessible(true);}catch(ReflectiveOperationException e){throw new ExceptionInInitializerError(e);}}
    private RecipeRegistration(){}
    private static RecipeManager manager(){return ((CraftServer)Bukkit.getServer()).getServer().getRecipeManager();}
    private static void flags(RecipeManager manager,FeatureFlagSet value){try{FLAGS.set(manager,value);}catch(IllegalAccessException e){throw new IllegalStateException("Unable to restore Paper recipe feature flags",e);}}
    static void run(Runnable action){
        if(!Bukkit.isPrimaryThread())throw new IllegalStateException("Recipe registration must run on the server thread");
        var manager=manager();var original=manager.recipes;var working=RecipeMap.createEmpty();original.values().forEach(working::addRecipe);
        FeatureFlagSet flags;try{flags=(FeatureFlagSet)FLAGS.get(manager);}catch(IllegalAccessException e){throw new IllegalStateException("Incompatible Paper recipe feature flags",e);}
        // Public batches still finalize between removal, addition and native remainder replacement.
        flags(manager,null);manager.recipes=working;Throwable failure=null;
        try{action.run();}catch(RuntimeException|Error e){manager.recipes=original;failure=e;throw e;}
        finally{
            flags(manager,flags);
            try{manager.finalizeRecipeLoading();}catch(RuntimeException|Error e){if(failure==null)throw e;failure.addSuppressed(e);}
        }
    }
    private static Boolean bulk(String name,Iterable<?> values){
        try{return (Boolean)org.bukkit.Server.class.getMethod(name,Iterable.class).invoke(Bukkit.getServer(),values);}
        catch(NoSuchMethodException oldPaper){return null;}
        catch(InvocationTargetException e){if(e.getCause() instanceof RuntimeException r)throw r;if(e.getCause() instanceof Error r)throw r;throw new IllegalStateException(e.getCause());}
        catch(IllegalAccessException e){throw new IllegalStateException("Unable to invoke Paper bulk recipe API",e);}
    }
    static void removeAll(Collection<NamespacedKey> keys){
        if(bulk("removeRecipes",keys)!=null)return;
        for(var key:keys)manager().recipes.removeRecipe(CraftNamespacedKey.toResourceKey(net.minecraft.core.registries.Registries.RECIPE,key));
    }
    static void addAll(List<Recipe> recipes){
        Boolean added=bulk("addRecipes",recipes);
        if(added!=null){if(!added&&!recipes.isEmpty())throw new IllegalStateException("Paper rejected recipe batch");return;}
        for(var recipe:recipes)if(!Bukkit.addRecipe(recipe))throw new IllegalStateException("Paper rejected recipe "+recipe);
    }
}
