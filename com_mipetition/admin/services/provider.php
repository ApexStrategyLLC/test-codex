 <?php
 \defined('_JEXEC') or die;
 
-use Joomla\CMS\DI\Container;
-use Joomla\CMS\DI\ServiceProviderInterface;
+use Joomla\DI\Container;
+use Joomla\DI\ServiceProviderInterface;
 use Joomla\CMS\Extension\Service\Provider\Component;
 use Joomla\Component\Mipetition\Administrator\Extension\MipetitionComponent;
 
 return new class implements ServiceProviderInterface
 {
     public function register(Container $container)
     {
         $container->registerServiceProvider(new Component(MipetitionComponent::class));
     }
 };
