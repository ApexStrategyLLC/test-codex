<?php
\defined('_JEXEC') or die;

use Joomla\DI\Container;
use Joomla\DI\ServiceProviderInterface;
use Joomla\CMS\Dispatcher\ComponentDispatcherFactoryInterface;
use Joomla\CMS\Extension\ComponentInterface;
use Joomla\CMS\Extension\Service\Provider\MVCComponent;
use Joomla\Component\Mipetition\Administrator\Extension\MipetitionComponent;
use Joomla\Component\Mipetition\Administrator\Dispatcher\Dispatcher;

return new class implements ServiceProviderInterface
{
    public function register(Container $container)
    {
        if (class_exists(\Joomla\CMS\Extension\Service\Provider\Component::class))
        {
            $container->registerServiceProvider(
                new \Joomla\CMS\Extension\Service\Provider\Component(MipetitionComponent::class)
            );
        }
        else
        {
            $container->set(
                ComponentInterface::class,
                function (Container $container)
                {
                    return new MipetitionComponent(
                        $container->get(ComponentDispatcherFactoryInterface::class)
                    );
                }
            );
        }

        $container->registerServiceProvider(new MVCComponent('Joomla\\Component\\Mipetition'));

        $container->set(
            ComponentDispatcherFactoryInterface::class,
            new Dispatcher()
        );
    }
};
