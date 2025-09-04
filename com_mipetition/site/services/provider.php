<?php
\defined('_JEXEC') or die;

use Joomla\DI\Container;
use Joomla\DI\ServiceProviderInterface;
use Joomla\CMS\Extension\Service\Provider\Component;
use Joomla\CMS\Extension\Service\Provider\MVCComponent;
use Joomla\Component\Mipetition\Site\Extension\MipetitionComponent;
use Joomla\CMS\Dispatcher\ComponentDispatcherFactoryInterface;
use Joomla\Component\Mipetition\Site\Dispatcher\Dispatcher;

return new class implements ServiceProviderInterface
{
    public function register(Container $container)
    {
        $container->registerServiceProvider(new Component(MipetitionComponent::class));
        $container->registerServiceProvider(new MVCComponent('Joomla\\Component\\Mipetition'));
        $container->set(
            ComponentDispatcherFactoryInterface::class,
            new Dispatcher()
        );
    }
};
